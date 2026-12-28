"""Powder Level Gauge & Alarm (Pico + HC-SR04 + HW-478 RGB + Status LED).

Inspired by Nathan Darnell's hopper level gauge & alarm concept:
https://github.com/nathandarnell/Reloading-Powder-Hopper-Level-Gauge-and-Alarm
"""

import json
import os
import select
import sys
from machine import Pin, PWM, time_pulse_us, reset
from time import sleep_us, sleep_ms, ticks_ms, ticks_diff

# =============================================================================
# CONFIGURATION & SETTINGS
# =============================================================================

SETTINGS_FILE = "powder_settings.json"
DEFAULT_SETTINGS = {
    "empty_cm": 10.0,      # Sensor distance when hopper is empty
    "full_cm": 3.0,        # Sensor distance when hopper is full
    "max_valid_cm": 20.0,  # Cap distance so wall/ceiling echoes read as fault
    "yellow_pct": 40,      # Caution (auto-clears, double-beep on entry)
    "red_pct": 10,         # Warning (steady alarm after red_alarm_s, latched)
    "red_alarm_s": 3,      # Test: 3s | Operational: 10–30s
}

# Sensor filtering & zone hysteresis
HYST_PCT = 3             # Prevents chatter/re-beeping right on a boundary
PING_INTERVAL_MS = 60    # 1 sonar ping every 60 ms (keeps echoes clean)
SAMPLES = 5              # Rolling average window
OUT_OF_RANGE_MS = 500    # Fault timeout (lid open / blocked / lost echo)

# Indicator & telemetry cadence
YELLOW_BEEP_1_END_MS = 100
YELLOW_BEEP_2_START_MS = 220
YELLOW_BEEP_2_END_MS = 320
LATCH_BLINK_MS = 500     # Unacked Red status LED blink period (50% duty)
STATE_HEARTBEAT_MS = 2_000  # Periodic sync so boot/reconnect never sticks Blue

# Tuned RGB color mix for the HW-478 module (external resistors installed)
YELLOW_RGB = (0.8, 0.6, 0.0)

# Pin assignments (kept in one spot so swaps are easy)
TRIG_PIN = 16
ECHO_PIN = 17
RGB_BLUE_PIN = 18
RGB_RED_PIN = 19
RGB_GREEN_PIN = 20
BUZZER_PIN = 27
MUTE_SW_PIN = 13
RESET_BTN_PIN = 12
STATUS_GREEN_PIN = 0     # 2-color R/G LED (common cathode -, 220 ohm per leg)
STATUS_RED_PIN = 1       # 2-color R/G LED (common cathode -, 220 ohm per leg)


# =============================================================================
# SETTINGS HELPERS
# =============================================================================

def config_valid(candidate):
    """Validate calibration bounds & zone ordering."""
    return (
        candidate["empty_cm"] > candidate["full_cm"]
        and candidate["max_valid_cm"] >= candidate["empty_cm"]
        and 0 <= candidate["red_pct"] < candidate["yellow_pct"] <= 100
        and candidate["red_alarm_s"] >= 1
    )


def save_settings(new_cfg):
    """Save powder settings atomically via temp file + os.rename()."""
    temp_file = SETTINGS_FILE + ".tmp"
    try:
        with open(temp_file, "w") as f:
            json.dump(new_cfg, f)
        os.rename(temp_file, SETTINGS_FILE)
        print("Settings saved:", new_cfg)
    except OSError as error:
        print("Could not save settings:", error)


def load_settings():
    """Load calibration & thresholds from flash, falling back safely."""
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return DEFAULT_SETTINGS.copy()
        result = DEFAULT_SETTINGS.copy()
        for key in DEFAULT_SETTINGS:
            val = data.get(key)
            if type(val) in (int, float):
                result[key] = val
        if not config_valid(result):
            return DEFAULT_SETTINGS.copy()
        return result
    except (OSError, ValueError):
        return DEFAULT_SETTINGS.copy()


cfg = load_settings()
print("Loaded powder settings:", cfg)


# =============================================================================
# PIN INITIALIZATION
# =============================================================================

trig = Pin(TRIG_PIN, Pin.OUT, value=0)
echo = Pin(ECHO_PIN, Pin.IN)

blue_pwm = PWM(Pin(RGB_BLUE_PIN), freq=1000)
red_pwm = PWM(Pin(RGB_RED_PIN), freq=1000)
green_pwm = PWM(Pin(RGB_GREEN_PIN), freq=1000)

buzzer = Pin(BUZZER_PIN, Pin.OUT, value=0)
mute_sw = Pin(MUTE_SW_PIN, Pin.IN, Pin.PULL_UP)      # Active-low toggle
reset_btn = Pin(RESET_BTN_PIN, Pin.IN, Pin.PULL_UP)  # KY-004 active-low button

status_green_led = Pin(STATUS_GREEN_PIN, Pin.OUT, value=0)
status_red_led = Pin(STATUS_RED_PIN, Pin.OUT, value=0)


# =============================================================================
# HARDWARE & STATE HELPERS
# =============================================================================

def set_rgb(r, g, b):
    """Set RGB LED brightness using 0.0 to 1.0."""
    red_pwm.duty_u16(int(r * 65535))
    green_pwm.duty_u16(int(g * 65535))
    blue_pwm.duty_u16(int(b * 65535))


def read_distance_cm():
    """Trigger one HC-SR04 ping and return distance in cm (or None on timeout)."""
    trig.off()
    sleep_us(2)
    trig.on()
    sleep_us(10)
    trig.off()

    # Wait up to 30,000 us (~5 m) for ECHO to go HIGH and return LOW
    pulse_us = time_pulse_us(echo, 1, 30_000)
    if pulse_us < 0:
        return None

    # Sound travels ~0.0343 cm/us; divide by 2 for the round trip
    return (pulse_us * 0.0343) / 2


def distance_to_pct(dist_cm):
    """Convert raw sensor distance into a clamped 0–100% hopper fill level."""
    pct_val = (cfg["empty_cm"] - dist_cm) / (cfg["empty_cm"] - cfg["full_cm"]) * 100
    return max(0.0, min(100.0, pct_val))


# Non-blocking USB serial reader (same pattern as Motor Control / Counter V2)
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)


# =============================================================================
# INITIAL RUNTIME STATE
# =============================================================================

readings = []
last_ping_ms = ticks_ms()
last_good_ping_ms = ticks_ms()
last_reset_state = reset_btn.value()

zone = "ok"
dist = None
pct = 100.0

yellow_beeped = False
double_beep_start_ms = None
red_entered_ms = None
red_alarm = False
alarm_acked = False

latch_blink_ms = ticks_ms()
last_sent_state = ""
last_state_send_ms = ticks_ms()


def handle_reset_or_ack():
    """Two-stage Master Caution Reset for the Powder Empty latch.

    - Still empty & unacked -> Acknowledge (silence buzzer & yellow chirp,
      switch status LED to solid Red, keep latch ON).
    - Refilled (zone != "empty") -> Clear latch & return status LED to Green.
    - Not latched yet -> Restart empty countdown timer cleanly.
    """
    global red_alarm, alarm_acked, red_entered_ms, double_beep_start_ms
    if red_alarm and zone == "empty" and not alarm_acked:
        alarm_acked = True
        double_beep_start_ms = None
        print("Alarm acknowledged (still empty!)")
    elif red_alarm and zone != "empty":
        red_alarm = False
        alarm_acked = False
        red_entered_ms = None
        print("Alarm cleared")
    elif not red_alarm:
        red_entered_ms = None


def get_state_json():
    """Return current powder level & alarm state as a compact JSON string."""
    muted = 0 if mute_sw.value() == 0 else 1
    return json.dumps({
        "powder_pct": 0 if dist is None else int(round(pct)),
        "powder_zone": "fault" if dist is None else zone,
        "powder_alarm": int(red_alarm),
        "powder_muted": muted,
        "powder_acked": int(alarm_acked),
    })


# =============================================================================
# MAIN LOOP
# =============================================================================

try:
    while True:
        now = ticks_ms()

        # ----- HC-SR04 Ultrasonic Sampling (rolling average + fault timeout) -----
        if ticks_diff(now, last_ping_ms) >= PING_INTERVAL_MS:
            last_ping_ms = now
            d = read_distance_cm()
            if d is not None and d > cfg["max_valid_cm"]:
                d = None
            if d is not None:
                last_good_ping_ms = now
                readings.append(d)
                if len(readings) > SAMPLES:
                    readings.pop(0)
                dist = sum(readings) / len(readings)
                pct = distance_to_pct(dist)
            elif ticks_diff(now, last_good_ping_ms) >= OUT_OF_RANGE_MS:
                readings.clear()
                dist = None

        # ----- Zone Classification (with hysteresis) & RGB Indicator -----
        if dist is None:
            set_rgb(0.0, 0.0, 1.0)  # Blue = out of range / lid open / fault
            red_entered_ms = None
            double_beep_start_ms = None
        else:
            if zone == "ok":
                if pct < cfg["red_pct"]:
                    zone = "empty"
                elif pct < cfg["yellow_pct"]:
                    zone = "low"
            elif zone == "low":
                if pct < cfg["red_pct"]:
                    zone = "empty"
                elif pct >= cfg["yellow_pct"] + HYST_PCT:
                    zone = "ok"
            elif zone == "empty":
                if pct >= cfg["yellow_pct"] + HYST_PCT:
                    zone = "ok"
                elif pct >= cfg["red_pct"] + HYST_PCT:
                    zone = "low"

            if zone == "ok":
                set_rgb(0.0, 1.0, 0.0)
                yellow_beeped = False
                red_entered_ms = None
            elif zone == "low":
                set_rgb(*YELLOW_RGB)
                red_entered_ms = None
                # Suppress Yellow's double-beep while a Red latch is active
                if not yellow_beeped and not red_alarm:
                    yellow_beeped = True
                    double_beep_start_ms = now
                    print("POWDER LOW (caution)")
            elif zone == "empty":
                set_rgb(1.0, 0.0, 0.0)
                if not red_alarm:
                    if red_entered_ms is None:
                        red_entered_ms = now
                    elif ticks_diff(now, red_entered_ms) >= cfg["red_alarm_s"] * 1000:
                        red_alarm = True
                        print("POWDER EMPTY (alarm latched)")

        # ----- Reset / Acknowledge Button (falling edge) -----
        current_reset = reset_btn.value()
        if last_reset_state == 1 and current_reset == 0:
            handle_reset_or_ack()
        last_reset_state = current_reset

        # ----- Buzzer Output (double-beep on Yellow, steady on Red) -----
        double_beep_on = False
        if double_beep_start_ms is not None:
            t = ticks_diff(now, double_beep_start_ms)
            if t < YELLOW_BEEP_1_END_MS or (YELLOW_BEEP_2_START_MS <= t < YELLOW_BEEP_2_END_MS):
                double_beep_on = True
            elif t >= YELLOW_BEEP_2_END_MS:
                double_beep_start_ms = None

        sound_allowed = (mute_sw.value() == 0)  # Flip to == 1 if switch feels backwards
        if dist is not None and sound_allowed and not alarm_acked and (red_alarm or double_beep_on):
            buzzer.on()
        else:
            buzzer.off()

        # ----- Latch Status LED (2-color R/G module) -----
        # Solid Green = alive & no latch | Blinking Red = unacked | Solid Red = acked
        if not red_alarm:
            status_green_led.on()
            status_red_led.off()
            latch_blink_ms = now
        elif alarm_acked:
            status_green_led.off()
            status_red_led.on()
        else:
            status_green_led.off()
            status_red_led.value(1 if (ticks_diff(now, latch_blink_ms) % LATCH_BLINK_MS) < (LATCH_BLINK_MS // 2) else 0)

        # ----- Non-blocking USB Serial Commands from the Pi -----
        if poll.poll(0):
            line = sys.stdin.readline().strip()
            if line == "GET_STATE":
                last_sent_state = ""  # Force a fresh STATE: push below
            elif line == "RESET_LATCH":
                handle_reset_or_ack()
            elif line == "REBOOT":
                print("Rebooting Powder Pico...")
                sleep_ms(150)
                reset()
            elif line.startswith("SET_CONFIG:"):
                # Live update calibration & alarm delay (no reboot needed).
                try:
                    incoming = json.loads(line[11:])
                    if isinstance(incoming, dict):
                        updated = cfg.copy()
                        for key in DEFAULT_SETTINGS:
                            val = incoming.get(key)
                            if type(val) in (int, float):
                                updated[key] = val
                        if config_valid(updated):
                            save_settings(updated)
                            cfg = updated
                            print("CONFIG_SAVED:", cfg)
                except ValueError:
                    pass

        # Push state on change OR every 2s heartbeat so boot/reconnect never sticks Blue
        state_json = get_state_json()
        if state_json != last_sent_state or ticks_diff(now, last_state_send_ms) >= STATE_HEARTBEAT_MS:
            print("STATE:" + state_json)
            last_sent_state = state_json
            last_state_send_ms = now

        sleep_ms(25)
except KeyboardInterrupt:
    print("Stopped.")
finally:
    set_rgb(0.0, 0.0, 0.0)
    for p in (red_pwm, green_pwm, blue_pwm):
        p.deinit()
    for gp in (RGB_BLUE_PIN, RGB_RED_PIN, RGB_GREEN_PIN):
        Pin(gp, Pin.OUT, value=0)
    buzzer.off()
    status_green_led.off()
    status_red_led.off()
    print("LED safely off.")
