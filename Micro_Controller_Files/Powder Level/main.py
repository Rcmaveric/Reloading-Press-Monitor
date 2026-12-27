# This is the start of the code. Basic but functional using a Sonar Distance sensor
"""Powder Level Gauge & Alarm (Pico + HC-SR04 + HW-478 RGB + Buzzer).

Inspired by Nathan Darnell's hopper level gauge & alarm concept:
https://github.com/nathandarnell/Reloading-Powder-Hopper-Level-Gauge-and-Alarm
"""

import json
import os
import select
import sys
from machine import Pin, PWM, time_pulse_us, reset
from time import sleep_us, sleep_ms, ticks_ms, ticks_diff

#----------------Start Pin assignments---------------
trig = Pin(16, Pin.OUT, value=0)
echo = Pin(17, Pin.IN)
blue_pwm  = PWM(Pin(18), freq=1000)
red_pwm   = PWM(Pin(19), freq=1000)
green_pwm = PWM(Pin(20), freq=1000)
buzzer    = Pin(27, Pin.OUT, value=0)
mute_sw   = Pin(13, Pin.IN, Pin.PULL_UP)   # Active-low toggle
reset_btn = Pin(12, Pin.IN, Pin.PULL_UP)   # KY-004 active-low button
#------------------End Pin assignments---------------

#--------------Constants section:--------------------

SETTINGS_FILE = "powder_settings.json"
DEFAULT_SETTINGS = {
    "empty_cm": 10.0,
    "full_cm": 3.0,
    "max_valid_cm": 20.0,  # Cap distance so wall/ceiling echoes read as out-of-range
    "yellow_pct": 40,      # Caution (auto-clears, 2 beeps on entry)
    "red_pct": 10,         # Warning (steady alarm after RED_ALARM_MS, latched)
}

HYST_PCT = 3             # Prevents chatter/re-beeping right on a boundary
PING_INTERVAL_MS = 60    # 1 sonar ping every 60 ms (keeps echoes clean)
SAMPLES = 5              # Rolling average window
RED_ALARM_MS = 3_000     # TEST VALUE (bump to 10_000-30_000 for real press!)

# Lid or sensor fault detection
last_good_ping_ms = ticks_ms()
last_ping_ms = ticks_ms()
OUT_OF_RANGE_MS = 500

#-------------Functions and Methods:-----------------

def load_settings():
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
        return result
    except (OSError, ValueError):
        return DEFAULT_SETTINGS.copy()


def save_settings(cfg):
    temp_file = SETTINGS_FILE + ".tmp"
    try:
        with open(temp_file, "w") as f:
            json.dump(cfg, f)
        os.rename(temp_file, SETTINGS_FILE)
        print("Settings saved:", cfg)
    except OSError as error:
        print("Could not save settings:", error)

def set_rgb(r, g, b):
    """Set R/G/B brightness using 0.0 to 1.0."""
    red_pwm.duty_u16(int(r * 65535))
    green_pwm.duty_u16(int(g * 65535))
    blue_pwm.duty_u16(int(b * 65535))

def read_distance_cm():
    # Send a clean 10-microsecond trigger pulse
    trig.off()
    sleep_us(2)
    trig.on()
    sleep_us(10)
    trig.off()

    # Wait up to 30,000 us (~5 m) for ECHO to go HIGH and return LOW
    pulse_us = time_pulse_us(echo, 1, 30_000)
    if pulse_us < 0:
        return None  # Timeout / out of range

    # Sound travels ~0.0343 cm/us; divide by 2 for the round trip
    return (pulse_us * 0.0343) / 2

def distance_to_pct(dist_cm):
    pct = (cfg["empty_cm"] - dist_cm) / (cfg["empty_cm"] - cfg["full_cm"]) * 100 
    return max(0.0, min(100.0, pct))

#-----------Helper's:-----------------------------
cfg = load_settings()
readings = []
last_reset_state = reset_btn.value()

# Non-blocking USB serial reader (same pattern as Motor Control / Counter)
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)
last_sent_state = ""

zone = "ok"
yellow_beeped = False
double_beep_start_ms = None
red_entered_ms = None
red_alarm = False
pct = 100.0
dist = None


def get_state_json():
    """Return current powder level state as a compact JSON string."""
    muted = 0 if mute_sw.value() == 0 else 1
    return json.dumps({
        "powder_pct": 0 if dist is None else int(round(pct)),
        "powder_zone": "fault" if dist is None else zone,
        "powder_alarm": int(red_alarm),
        "powder_muted": muted,
    })

#-----------------The Loop:---------------------------
try:
    while True:
        now = ticks_ms()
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
        if dist is None:
            set_rgb(0.0, 0.0, 1.0)  # Blue = out of range / lid open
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
                set_rgb(0.8, 0.6, 0.0)  # Your tuned yellow!
                red_entered_ms = None
                if not yellow_beeped:
                    yellow_beeped = True
                    double_beep_start_ms = now
                    print("POWDER LOW (caution)")
            elif zone == "empty":  # "empty"
                set_rgb(1.0, 0.0, 0.0)
                if not red_alarm:
                    if red_entered_ms is None:
                        red_entered_ms = now
                    elif ticks_diff(now, red_entered_ms) >= RED_ALARM_MS:
                        red_alarm = True
                        print("POWDER EMPTY (alarm latched)")
        current_reset = reset_btn.value()
        if last_reset_state == 1 and current_reset == 0:
            red_alarm = False
            red_entered_ms = None
            print("Alarm reset")
        last_reset_state = current_reset
        double_beep_on = False
        if double_beep_start_ms is not None:
            t = ticks_diff(now, double_beep_start_ms)
            if t < 100 or (220 <= t < 320):
                double_beep_on = True
            elif t >= 320:
                double_beep_start_ms = None
        sound_allowed = (mute_sw.value() == 0)  # Flip to == 1 if switch feels backwards!
        if dist is not None and sound_allowed and (red_alarm or double_beep_on):
            buzzer.on()
        else:
            buzzer.off()

        # Check for USB serial commands from the Pi (non-blocking)
        if poll.poll(0):
            line = sys.stdin.readline().strip()
            if line == "GET_STATE":
                last_sent_state = ""  # Force a fresh STATE: push below
            elif line == "RESET_LATCH":
                red_alarm = False
                red_entered_ms = None
                print("Alarm reset (GUI)")
            elif line == "REBOOT":
                print("Rebooting Powder Pico...")
                sleep_ms(150)
                reset()
            elif line.startswith("SET_CONFIG:"):
                # Update calibration & zone thresholds from GUI Settings and save to flash.
                try:
                    incoming = json.loads(line[11:])
                    if isinstance(incoming, dict):
                        updated = cfg.copy()
                        for key in DEFAULT_SETTINGS:
                            val = incoming.get(key)
                            if type(val) in (int, float):
                                updated[key] = val
                        if (
                            updated["empty_cm"] > updated["full_cm"]
                            and updated["max_valid_cm"] >= updated["empty_cm"]
                            and 0 <= updated["red_pct"] < updated["yellow_pct"] <= 100
                        ):
                            save_settings(updated)
                            cfg = updated
                            print("CONFIG_SAVED:", cfg)
                except ValueError:
                    pass

        # Push state to the Pi only when something changed
        state_json = get_state_json()
        if state_json != last_sent_state:
            print("STATE:" + state_json)
            last_sent_state = state_json

        sleep_ms(25)
except KeyboardInterrupt:
    print("Stopped.")
finally:
    set_rgb(0.0, 0.0, 0.0)
    for p in (red_pwm, green_pwm, blue_pwm):
        p.deinit()
    for gp in (18, 19, 20):
        Pin(gp, Pin.OUT, value=0)
    buzzer.off()
    print("LED safely off.")