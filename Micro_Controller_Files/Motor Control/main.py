import sys
import select
import json
import os
from machine import Pin, PWM, ADC, reset
from time import sleep_ms, ticks_ms, ticks_diff

# =============================================================================
# CONFIGURATION & SETTINGS
# =============================================================================

# Hysteresis thresholds for LDR watchdogs
ON_THRESHOLD = 28_000   # bright enough to trigger feed (hopper/tube low)
OFF_THRESHOLD = 22_000  # dark enough to stop feed (hopper/tube full)

# Audible warning settings (active-high buzzer)
BUZZER_ENABLED = True
YELLOW_PERIOD_MS = 2_000  # 1 chirp every 2 seconds
YELLOW_ON_MS = 100        # chirp length
RED_PERIOD_MS = 500       # fast pulse: 2 beeps per second
RED_ON_MS = 200           # beep length
LATCH_BLINK_MS = 500      # unacked Red LED blink period (50% duty)

# Persistent settings stored on the Pico's flash memory.
SETTINGS_FILE = "feeder_settings.json"
DEFAULT_SETTINGS = {
    "use_case_feeder": True,
    "use_bullet_feeder": True,
    "case_speed_pct": 0,    # Defaults to 0% (safe on boot) — raise speed before testing motors!
    "bullet_speed_pct": 0,  # Defaults to 0% (safe on boot) — raise speed before testing motors!
    "low_s": 5,     # Test: 5s | Operational: 120s (2 min)
    "empty_s": 10,  # Test: 10s | Operational: 300s (5 min)
}
# Wait 2s after the last +/- press before writing to flash (reduces flash wear
# and keeps rapid button tapping snappy!).
SAVE_DELAY_MS = 2_000

# Pin assignments (kept in one spot so swaps are easy)
CASE_MOTOR_PIN = 20       # PWM output
CASE_LDR_PIN = 28         # ADC2
CASE_GREEN_LED_PIN = 15   # 
CASE_YELLOW_LED_PIN = 19
CASE_RED_LED_PIN = 18

BULLET_MOTOR_PIN = 22     # PWM output
BULLET_LDR_PIN = 27       # ADC1
BULLET_GREEN_LED_PIN = 16
BULLET_YELLOW_LED_PIN = 0
BULLET_RED_LED_PIN = 1

BUZZER_PIN = 21


# =============================================================================
# SETTINGS HELPERS
# =============================================================================

def load_settings():
    """Load saved feeder config & speeds from flash, falling back safely."""
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return DEFAULT_SETTINGS.copy()
        result = DEFAULT_SETTINGS.copy()
        for key in ("use_case_feeder", "use_bullet_feeder"):
            val = data.get(key)
            if type(val) is bool:
                result[key] = val
        for key in ("case_speed_pct", "bullet_speed_pct"):
            val = data.get(key)
            # Exact `type(val) is int` check so booleans can't sneak in as 0/1.
            if type(val) is int and 0 <= val <= 100:
                result[key] = val
        for key in ("low_s", "empty_s"):
            val = data.get(key)
            if type(val) in (int, float) and val >= 1:
                result[key] = val
        if result["empty_s"] <= result["low_s"]:
            result["low_s"] = DEFAULT_SETTINGS["low_s"]
            result["empty_s"] = DEFAULT_SETTINGS["empty_s"]
        return result
    except (OSError, ValueError):
        # First boot (file missing) or corrupted JSON -> create defaults cleanly.
        return DEFAULT_SETTINGS.copy()


def save_settings(cfg):
    """Save feeder config & speeds to flash atomically (.tmp + rename)."""
    temp_file = SETTINGS_FILE + ".tmp"
    try:
        with open(temp_file, "w") as f:
            json.dump(cfg, f)
        os.rename(temp_file, SETTINGS_FILE)
        print(
            "Settings saved:",
            "Case=" + str(cfg["use_case_feeder"]),
            cfg["case_speed_pct"], "%",
            "| Bullet=" + str(cfg["use_bullet_feeder"]),
            cfg["bullet_speed_pct"], "%",
            "|", cfg["low_s"], "s /", cfg["empty_s"], "s",
        )
    except OSError as error:
        print("Could not save settings:", error)


cfg = load_settings()
use_case = cfg["use_case_feeder"]
use_bullet = cfg["use_bullet_feeder"]
case_speed_pct = cfg["case_speed_pct"]
bullet_speed_pct = cfg["bullet_speed_pct"]
low_s = cfg["low_s"]
empty_s = cfg["empty_s"]

print(
    "Loaded:",
    "Case=" + str(use_case), case_speed_pct, "%",
    "| Bullet=" + str(use_bullet), bullet_speed_pct, "%",
    "|", low_s, "s /", empty_s, "s",
)
if (use_case and case_speed_pct == 0) or (use_bullet and bullet_speed_pct == 0):
    print("Note: speed is 0% — increase speed (+ button or GUI slider) before testing motors.")

# Make sure feeder_settings.json exists on first boot
try:
    os.stat(SETTINGS_FILE)
except OSError:
    save_settings(cfg)


# =============================================================================
# CONDITIONAL PIN INITIALIZATION
# Disabled channels never touch their GPIOs (matches Counter V2).
# =============================================================================

# Always-on shared controls
buttons = {
    "latch_reset":   Pin(12, Pin.IN, Pin.PULL_UP),
    "buzzer_enable": Pin(13, Pin.IN, Pin.PULL_UP),
}
buzzer = Pin(BUZZER_PIN, Pin.OUT, value=0)

# Case feeder channel
if use_case:
    case_motor = PWM(Pin(CASE_MOTOR_PIN), freq=1000)
    case_ldr = ADC(Pin(CASE_LDR_PIN))
    case_green_led = Pin(CASE_GREEN_LED_PIN, Pin.OUT, value=0)
    case_yellow_led = Pin(CASE_YELLOW_LED_PIN, Pin.OUT, value=0)
    case_red_led = Pin(CASE_RED_LED_PIN, Pin.OUT, value=0)
    buttons["case_up"] = Pin(6, Pin.IN, Pin.PULL_UP)
    buttons["case_down"] = Pin(7, Pin.IN, Pin.PULL_UP)
    buttons["case_feed"] = Pin(10, Pin.IN, Pin.PULL_UP)
    buttons["case_auto_btn"] = Pin(14, Pin.IN, Pin.PULL_UP)
else:
    case_motor = None
    case_ldr = None
    case_green_led = None
    case_yellow_led = None
    case_red_led = None

# Bullet feeder channel
if use_bullet:
    bullet_motor = PWM(Pin(BULLET_MOTOR_PIN), freq=1000)
    bullet_ldr = ADC(Pin(BULLET_LDR_PIN))
    bullet_green_led = Pin(BULLET_GREEN_LED_PIN, Pin.OUT, value=0)
    bullet_yellow_led = Pin(BULLET_YELLOW_LED_PIN, Pin.OUT, value=0)
    bullet_red_led = Pin(BULLET_RED_LED_PIN, Pin.OUT, value=0)
    buttons["bullet_up"] = Pin(8, Pin.IN, Pin.PULL_UP)
    buttons["bullet_down"] = Pin(9, Pin.IN, Pin.PULL_UP)
    buttons["bullet_feed"] = Pin(11, Pin.IN, Pin.PULL_UP)
    buttons["bullet_auto_btn"] = Pin(17, Pin.IN, Pin.PULL_UP)
else:
    bullet_motor = None
    bullet_ldr = None
    bullet_green_led = None
    bullet_yellow_led = None
    bullet_red_led = None

# Remember last state so each button press steps ONCE (falling edge 1 -> 0).
last = {name: pin.value() for name, pin in buttons.items()}


# =============================================================================
# HARDWARE & STATE HELPERS
# =============================================================================

def set_pct(pwm, pct):
    """Convert 0-100% into MicroPython's 0-65535 duty_u16 range."""
    if pwm is not None:
        pwm.duty_u16(int(pct * 65535 / 100))


def just_pressed(name):
    if name not in buttons:
        return False
    current = buttons[name].value()
    fired = (last[name] == 1 and current == 0)
    last[name] = current
    return fired


def update_channel_leds(green_led, yellow_led, red_led, is_low, is_empty, is_acked, blink_on):
    """Drive 3 discrete status LEDs so only one is lit at a time.

    - Clear: Green solid
    - Low (caution): Yellow solid
    - Empty (unacked): Red blinking
    - Empty (acked): Red solid
    """
    if green_led is None:
        return
    if is_empty:
        green_led.off()
        yellow_led.off()
        red_led.value(1 if (is_acked or blink_on) else 0)
    elif is_low:
        green_led.off()
        yellow_led.on()
        red_led.off()
    else:
        green_led.on()
        yellow_led.off()
        red_led.off()


def current_cfg_dict():
    return {
        "use_case_feeder": use_case,
        "use_bullet_feeder": use_bullet,
        "case_speed_pct": case_speed_pct,
        "bullet_speed_pct": bullet_speed_pct,
        "low_s": low_s,
        "empty_s": empty_s,
    }


def mark_settings_dirty():
    global settings_dirty, last_save_change_ms
    settings_dirty = True
    last_save_change_ms = ticks_ms()


# Non-blocking USB serial reader (same pattern as Counter V2 / Powder Level)
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

# =============================================================================
# INITIAL RUNTIME STATE
# =============================================================================

case_auto = False
bullet_auto = False
case_needs_feed = False
bullet_needs_feed = False
case_remote_feed = False
bullet_remote_feed = False

settings_dirty = False
last_save_change_ms = ticks_ms()
last_sent_state = ""

# Ensure motors start safely off
set_pct(case_motor, 0)
set_pct(bullet_motor, 0)

buzzer_start_ms = ticks_ms()
latch_blink_ms = ticks_ms()

# Case feeder watchdog & independent Ack flag
case_last_needs_feed = False
case_last_feed_ms = ticks_ms()
case_low = False
case_empty = False
case_acked = False

# Bullet feeder watchdog & independent Ack flag
bullet_last_needs_feed = False
bullet_last_feed_ms = ticks_ms()
bullet_low = False
bullet_empty = False
bullet_acked = False


def handle_reset_or_ack():
    """Two-stage Master Caution Reset evaluated independently per channel.

    - Still empty & unacked -> Acknowledge (silence THAT channel's buzzer,
      keep its Red latch & Auto stop ON).
    - Refilled (not needs_feed) -> Clear THAT channel's latch & Ack flag.
    - Yellow-only / normal -> Clear Yellow & restart timer.
    """
    global case_last_feed_ms, case_low, case_empty, case_acked
    global bullet_last_feed_ms, bullet_low, bullet_empty, bullet_acked
    now = ticks_ms()

    if use_case:
        if case_empty and case_needs_feed and not case_acked:
            case_acked = True
            print("CASE alarm acknowledged (still empty!)")
        elif case_empty and not case_needs_feed:
            case_last_feed_ms = now
            case_low = False
            case_empty = False
            case_acked = False
            print("CASE latch cleared")
        elif not case_empty:
            case_last_feed_ms = now
            case_low = False

    if use_bullet:
        if bullet_empty and bullet_needs_feed and not bullet_acked:
            bullet_acked = True
            print("BULLET alarm acknowledged (still empty!)")
        elif bullet_empty and not bullet_needs_feed:
            bullet_last_feed_ms = now
            bullet_low = False
            bullet_empty = False
            bullet_acked = False
            print("BULLET latch cleared")
        elif not bullet_empty:
            bullet_last_feed_ms = now
            bullet_low = False


def get_state_json():
    return json.dumps({
        "use_case_feeder": int(use_case),
        "use_bullet_feeder": int(use_bullet),
        "case_pct": case_speed_pct,
        "case_auto": int(case_auto),
        "case_low": int(case_low),
        "case_empty": int(case_empty),
        "case_acked": int(case_acked),
        "bullet_pct": bullet_speed_pct,
        "bullet_auto": int(bullet_auto),
        "bullet_low": int(bullet_low),
        "bullet_empty": int(bullet_empty),
        "bullet_acked": int(bullet_acked),
    })


# =============================================================================
# MAIN LOOP
# =============================================================================

try:
    while True:
        now = ticks_ms()

        # ----- Case Feeder Channel -----
        if use_case:
            case_reading = case_ldr.read_u16()
            case_feed = (buttons["case_feed"].value() == 0) or case_remote_feed

            # Watchdog
            if case_auto and case_needs_feed:
                if case_needs_feed != case_last_needs_feed:
                    case_last_feed_ms = now
                case_elapsed_ms = ticks_diff(now, case_last_feed_ms)
                if not case_low and case_elapsed_ms >= low_s * 1000:
                    case_low = True
                    print("CASE LOW")
                if not case_empty and case_elapsed_ms >= empty_s * 1000:
                    case_empty = True
                    case_acked = False
                    print("CASE HOPPER EMPTY")
            else:
                case_last_feed_ms = now
                if case_low and not case_empty and not case_needs_feed:
                    case_low = False
                    print("CASE LOW cleared")
            case_last_needs_feed = case_needs_feed

            # Speed adjustments
            if just_pressed("case_up"):
                case_speed_pct = min(100, case_speed_pct + 5)
                mark_settings_dirty()
                print("CASE:", case_speed_pct, "%")
            if just_pressed("case_down"):
                case_speed_pct = max(0, case_speed_pct - 5)
                mark_settings_dirty()
                print("CASE:", case_speed_pct, "%")

            # Hysteresis LDR check
            if case_reading <= OFF_THRESHOLD:
                case_needs_feed = False
            elif case_reading > ON_THRESHOLD:
                case_needs_feed = True

            # Auto toggle
            if just_pressed("case_auto_btn"):
                case_auto = not case_auto
                print("Case Auto:", case_auto)

            # Motor drive (Yellow keeps running; Red stops Auto until cleared)
            case_should_run = (case_auto and case_needs_feed and not case_empty) or case_feed
            set_pct(case_motor, case_speed_pct if case_should_run else 0)

        # ----- Bullet Feeder Channel -----
        if use_bullet:
            bullet_reading = bullet_ldr.read_u16()
            bullet_feed = (buttons["bullet_feed"].value() == 0) or bullet_remote_feed

            # Watchdog
            if bullet_auto and bullet_needs_feed:
                if bullet_needs_feed != bullet_last_needs_feed:
                    bullet_last_feed_ms = now
                bullet_elapsed_ms = ticks_diff(now, bullet_last_feed_ms)
                if not bullet_low and bullet_elapsed_ms >= low_s * 1000:
                    bullet_low = True
                    print("BULLET LOW")
                if not bullet_empty and bullet_elapsed_ms >= empty_s * 1000:
                    bullet_empty = True
                    bullet_acked = False
                    print("BULLET HOPPER EMPTY")
            else:
                bullet_last_feed_ms = now
                if bullet_low and not bullet_empty and not bullet_needs_feed:
                    bullet_low = False
                    print("BULLET LOW cleared")
            bullet_last_needs_feed = bullet_needs_feed

            # Speed adjustments
            if just_pressed("bullet_up"):
                bullet_speed_pct = min(100, bullet_speed_pct + 5)
                mark_settings_dirty()
                print("BULLET:", bullet_speed_pct, "%")
            if just_pressed("bullet_down"):
                bullet_speed_pct = max(0, bullet_speed_pct - 5)
                mark_settings_dirty()
                print("BULLET:", bullet_speed_pct, "%")

            # Hysteresis LDR check
            if bullet_reading <= OFF_THRESHOLD:
                bullet_needs_feed = False
            elif bullet_reading > ON_THRESHOLD:
                bullet_needs_feed = True

            # Auto toggle
            if just_pressed("bullet_auto_btn"):
                bullet_auto = not bullet_auto
                print("Bullet Auto:", bullet_auto)

            # Motor drive (Yellow keeps running; Red stops Auto until cleared)
            bullet_should_run = (bullet_auto and bullet_needs_feed and not bullet_empty) or bullet_feed
            set_pct(bullet_motor, bullet_speed_pct if bullet_should_run else 0)

        # Save to flash once you've stopped tapping +/- for SAVE_DELAY_MS.
        if settings_dirty and ticks_diff(now, last_save_change_ms) >= SAVE_DELAY_MS:
            save_settings(current_cfg_dict())
            settings_dirty = False

        # Shared Latch Reset / Acknowledge button
        if just_pressed("latch_reset"):
            handle_reset_or_ack()

        # Per-channel discrete status LEDs (one LED lit per active channel)
        blink_on = (ticks_diff(now, latch_blink_ms) % LATCH_BLINK_MS) < (LATCH_BLINK_MS // 2)
        if not ((use_case and case_empty and not case_acked) or (use_bullet and bullet_empty and not bullet_acked)):
            latch_blink_ms = now
        if use_case:
            update_channel_leds(
                case_green_led, case_yellow_led, case_red_led,
                case_low, case_empty, case_acked, blink_on,
            )
        if use_bullet:
            update_channel_leds(
                bullet_green_led, bullet_yellow_led, bullet_red_led,
                bullet_low, bullet_empty, bullet_acked, blink_on,
            )

        # Independent per-channel audible warning:
        # Acking Case does NOT silence Bullet Low/Empty (and vice versa).
        buzzer_allowed = BUZZER_ENABLED and (buttons["buzzer_enable"].value() == 0)
        red_buzz = (
            (use_case and case_empty and not case_acked)
            or (use_bullet and bullet_empty and not bullet_acked)
        )
        yellow_buzz = (
            (use_case and case_low and not case_empty and not case_acked)
            or (use_bullet and bullet_low and not bullet_empty and not bullet_acked)
        )

        if buzzer_allowed and red_buzz:
            phase = ticks_diff(now, buzzer_start_ms) % RED_PERIOD_MS
            buzzer.value(1 if phase < RED_ON_MS else 0)
        elif buzzer_allowed and yellow_buzz:
            phase = ticks_diff(now, buzzer_start_ms) % YELLOW_PERIOD_MS
            buzzer.value(1 if phase < YELLOW_ON_MS else 0)
        else:
            buzzer.off()
            buzzer_start_ms = now

        # Check for USB serial commands from the Pi (non-blocking)
        if poll.poll(0):
            line = sys.stdin.readline().strip()
            if line == "GET_STATE":
                last_sent_state = ""  # Force a fresh STATE: push below
            elif line == "RESET_LATCH":
                handle_reset_or_ack()
            elif line == "CASE_AUTO:1" and use_case:
                case_auto = True
            elif line == "CASE_AUTO:0" and use_case:
                case_auto = False
            elif line == "BULLET_AUTO:1" and use_bullet:
                bullet_auto = True
            elif line == "BULLET_AUTO:0" and use_bullet:
                bullet_auto = False
            elif line == "CASE_FEED:1" and use_case:
                case_remote_feed = True
            elif line == "CASE_FEED:0" and use_case:
                case_remote_feed = False
            elif line == "BULLET_FEED:1" and use_bullet:
                bullet_remote_feed = True
            elif line == "BULLET_FEED:0" and use_bullet:
                bullet_remote_feed = False
            elif line.startswith("CASE_SPEED:") and use_case:
                try:
                    case_speed_pct = max(0, min(100, int(line.split(":", 1)[1])))
                    mark_settings_dirty()
                except ValueError:
                    pass
            elif line.startswith("BULLET_SPEED:") and use_bullet:
                try:
                    bullet_speed_pct = max(0, min(100, int(line.split(":", 1)[1])))
                    mark_settings_dirty()
                except ValueError:
                    pass
            elif line == "REBOOT":
                print("Rebooting Feeder Pico...")
                sleep_ms(150)
                reset()
            elif line.startswith("SET_CONFIG:"):
                try:
                    incoming = json.loads(line[11:])
                    if isinstance(incoming, dict):
                        new_use_case = incoming.get("use_case_feeder", use_case)
                        new_use_bullet = incoming.get("use_bullet_feeder", use_bullet)
                        new_low = incoming.get("low_s", low_s)
                        new_empty = incoming.get("empty_s", empty_s)
                        if (
                            type(new_use_case) is bool
                            and type(new_use_bullet) is bool
                            and type(new_low) in (int, float)
                            and type(new_empty) in (int, float)
                            and 1 <= new_low < new_empty
                        ):
                            channels_changed = (
                                new_use_case != use_case or new_use_bullet != use_bullet
                            )
                            use_case = new_use_case
                            use_bullet = new_use_bullet
                            low_s = new_low
                            empty_s = new_empty
                            save_settings(current_cfg_dict())
                            settings_dirty = False
                            if channels_changed:
                                print("Channel config changed -> rebooting Feeder Pico...")
                                sleep_ms(150)
                                reset()
                            else:
                                print("CONFIG_SAVED:", low_s, empty_s)
                except ValueError:
                    pass

        # Push state to the Pi ONLY when something changed
        state_json = get_state_json()
        if state_json != last_sent_state:
            print("STATE:" + state_json)
            last_sent_state = state_json

        sleep_ms(20)
except KeyboardInterrupt:
    print("Stopped.")
finally:
    if settings_dirty:
        save_settings(current_cfg_dict())
    set_pct(case_motor, 0)
    set_pct(bullet_motor, 0)
    if case_motor is not None:
        case_motor.deinit()
        Pin(CASE_MOTOR_PIN, Pin.OUT, value=0)
    if bullet_motor is not None:
        bullet_motor.deinit()
        Pin(BULLET_MOTOR_PIN, Pin.OUT, value=0)
    for led in (
        case_green_led, case_yellow_led, case_red_led,
        bullet_green_led, bullet_yellow_led, bullet_red_led,
    ):
        if led is not None:
            led.off()
    buzzer.off()
    print("Outputs safely off.")
