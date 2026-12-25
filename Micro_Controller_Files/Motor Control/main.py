import sys
import select
import json
import os
from machine import Pin, PWM, ADC
from time import sleep_ms, ticks_ms, ticks_diff

#------------ Start of Pin assignments------------------
# Outputs (Pin 20 = Case Feeder, Pin 22 = Bullet Feeder)
case_motor = PWM(Pin(20), freq=1000)
bullet_motor = PWM(Pin(22), freq=1000)

# Caution and warning light.
yellow_led = Pin(19, Pin.OUT, value=0)
red_led = Pin(18, Pin.OUT, value=0)

# Active-low buttons (PULL_UP: 0 = pressed, 1 = released)
buttons = {
    "case_up":         Pin(6, Pin.IN, Pin.PULL_UP),
    "case_down":       Pin(7, Pin.IN, Pin.PULL_UP),
    "bullet_up":       Pin(8, Pin.IN, Pin.PULL_UP),
    "bullet_down":     Pin(9, Pin.IN, Pin.PULL_UP),
    "case_feed":       Pin(10, Pin.IN, Pin.PULL_UP),
    "bullet_feed":     Pin(11, Pin.IN, Pin.PULL_UP),
    "case_auto_btn":   Pin(14, Pin.IN, Pin.PULL_UP),
    "bullet_auto_btn": Pin(17, Pin.IN, Pin.PULL_UP),
    "latch_reset":     Pin(12, Pin.IN, Pin.PULL_UP),
    "buzzer_enable":   Pin(13, Pin.IN, Pin.PULL_UP),
}

# LDR assignment
case_ldr = ADC(Pin(28))
bullet_ldr = ADC(Pin(27))

# Buzzer
buzzer = Pin(21, Pin.OUT, value=0)

#------------ End of Pin assignments------------------

#-------------Constants section for configurations----

# Hysteresis thresholds + state flags
# Hysteresis is the dependence of the state of a system on its history
ON_THRESHOLD = 28_000 # bright enough to turn ON.
OFF_THRESHOLD = 22_000 # Dark enough to turn OFF.

# Timings for cautions and warning latches
LOW_MS = 5_000 # This is set to a low value for testing. (real: 120_000 = 2 min). Low warning
EMPTY_MS = 10_000 # This is set to a low value for testing.(real: 300_000 = 5 min). Empty caution

# Audible warning settings (active-high buzzer)
BUZZER_ENABLED = True
YELLOW_PERIOD_MS = 2_000  # 1 chirp every 2 seconds
YELLOW_ON_MS = 100        # chirp length
RED_PERIOD_MS = 500       # fast pulse: 2 beeps per second
RED_ON_MS = 200           # beep length

# Persistent speed settings stored on the Pico's flash memory.
SETTINGS_FILE = "feeder_settings.json"
DEFAULT_SETTINGS = {"case_speed_pct": 0, "bullet_speed_pct": 0}
# Wait 2s after the last +/- press before writing to flash (reduces flash wear
# and keeps rapid button tapping snappy!).
SAVE_DELAY_MS = 2_000

#---------------------End of Constants----------------

# Remember last state so each button press steps ONCE (falling edge 1 -> 0).
last = {name: pin.value() for name, pin in buttons.items()}

# Function or method definitions:
def set_pct(pwm, pct):
    """Convert 0-100% into MicroPython's 0-65535 duty_u16 range."""
    pwm.duty_u16(int(pct * 65535 / 100))


def just_pressed(name):
    current = buttons[name].value()
    fired = (last[name] == 1 and current == 0)
    last[name] = current
    return fired


def load_settings():
    """Load saved feeder speeds from flash, falling back safely to defaults."""
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return DEFAULT_SETTINGS.copy()
        result = DEFAULT_SETTINGS.copy()
        for key in ("case_speed_pct", "bullet_speed_pct"):
            val = data.get(key)
            # Exact `type(val) is int` check so booleans can't sneak in as 0/1.
            if type(val) is int and 0 <= val <= 100:
                result[key] = val
        return result
    except (OSError, ValueError):
        # First boot (file missing) or corrupted JSON -> use defaults cleanly.
        return DEFAULT_SETTINGS.copy()


def save_settings(case_pct, bullet_pct):
    """Save feeder speeds to flash via a temp file + rename (MicroPython-safe)."""
    temp_file = SETTINGS_FILE + ".tmp"
    try:
        with open(temp_file, "w") as f:
            json.dump({"case_speed_pct": case_pct, "bullet_speed_pct": bullet_pct}, f)
        os.rename(temp_file, SETTINGS_FILE)
        print("Settings saved: Case", case_pct, "% / Bullet", bullet_pct, "%")
    except OSError as error:
        print("Could not save settings:", error)

# Non-blocking USB serial reader (same pattern as Counter/main.py)
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

#-------- Sets our starting Values--------
# Start with each feeder safely off
case_auto = False
bullet_auto = False

# Some motors need a higher starting duty cycle. Change comments below if needed.
# Dont forget to test your motors and set the lowest value need to start the motor.
# case_speed_pct = 60
# bullet_speed_pct = 60
# Load last saved feeder speeds from flash (defaults to 0% / 0% on first boot).
saved = load_settings()
case_speed_pct = saved["case_speed_pct"]
bullet_speed_pct = saved["bullet_speed_pct"]
print("Loaded speeds: Case", case_speed_pct, "% / Bullet", bullet_speed_pct, "%")

# Tracks unsaved speed changes so we only write to flash 2s after tapping stops.
settings_dirty = False
last_save_change_ms = ticks_ms()

# Start the states as a boolean for tracking:
case_needs_feed = False
bullet_needs_feed = False

# Remote Feed flags from the GUI (OR'd with the physical buttons)
case_remote_feed = False
bullet_remote_feed = False

# Tracks last JSON line sent so we only print STATE: when something changes
last_sent_state = ""

# Motor starting values (safely off until Auto or Feed is triggered):
set_pct(case_motor, 0)
set_pct(bullet_motor, 0)

# Buzzer starting time stamp
buzzer_start_ms = ticks_ms()

# Case feeder watchdog:
case_last_needs_feed = case_needs_feed
case_last_feed_ms = ticks_ms()
case_low = False # (Yellow latch)
case_empty = False # (Red latch)

# Bullet feeder watchdog:
bullet_last_needs_feed = bullet_needs_feed
bullet_last_feed_ms = ticks_ms()
bullet_low = False # (Yellow latch)
bullet_empty = False # (Red latch)

def reset_latches():
    global case_last_feed_ms, case_low, case_empty
    global bullet_last_feed_ms, bullet_low, bullet_empty
    case_last_feed_ms = ticks_ms()
    case_low = False
    case_empty = False
    bullet_last_feed_ms = ticks_ms()
    bullet_low = False
    bullet_empty = False


def get_state_json():
    return json.dumps({
        "case_pct": case_speed_pct,
        "case_auto": int(case_auto),
        "case_low": int(case_low),
        "case_empty": int(case_empty),
        "bullet_pct": bullet_speed_pct,
        "bullet_auto": int(bullet_auto),
        "bullet_low": int(bullet_low),
        "bullet_empty": int(bullet_empty),
    })

try:
    while True:
        # Always call inside the loop to keep readings current.
        # These are the checks we want to run every loop.
        # If called outside the loop then reading will be a snap shot and never change
        case_reading = case_ldr.read_u16()
        bullet_reading = bullet_ldr.read_u16()
        case_feed = (buttons["case_feed"].value() == 0) or case_remote_feed
        bullet_feed = (buttons["bullet_feed"].value() == 0) or bullet_remote_feed       

        # Case feeder watchdog check:
        if case_auto and case_needs_feed:
            if case_needs_feed != case_last_needs_feed:
                case_last_feed_ms = ticks_ms()

            case_elapsed_ms = ticks_diff(ticks_ms(), case_last_feed_ms)
            if not case_low and case_elapsed_ms >= LOW_MS:
                case_low = True
                print("CASE LOW")
            if not case_empty and case_elapsed_ms >= EMPTY_MS:
                case_empty = True
                print("CASE HOPPER EMPTY")
        else:
            case_last_feed_ms = ticks_ms()
            if case_low and not case_empty and not case_needs_feed:
                case_low = False
                print("CASE LOW cleared")
        case_last_needs_feed = case_needs_feed

        # Bullet feeder watchdog check:
        if bullet_auto and bullet_needs_feed:
            if bullet_needs_feed != bullet_last_needs_feed:
                bullet_last_feed_ms = ticks_ms()
            bullet_elapsed_ms = ticks_diff(ticks_ms(), bullet_last_feed_ms)
            if not bullet_low and bullet_elapsed_ms >= LOW_MS:
                bullet_low = True
                print("BULLET LOW")
            if not bullet_empty and bullet_elapsed_ms >= EMPTY_MS:
                bullet_empty = True
                print("BULLET HOPPER EMPTY")
        else:
            bullet_last_feed_ms = ticks_ms()
            if bullet_low and not bullet_empty and not bullet_needs_feed:
                bullet_low = False
                print("BULLET LOW cleared")
        bullet_last_needs_feed = bullet_needs_feed

        # This is our speed change section to control the feeders
        if just_pressed("case_up"):
            case_speed_pct = min(100, case_speed_pct + 5)
            settings_dirty = True
            last_save_change_ms = ticks_ms()
            print("CASE:", case_speed_pct, "%")
        if just_pressed("case_down"):
            case_speed_pct = max(0, case_speed_pct - 5)
            settings_dirty = True
            last_save_change_ms = ticks_ms()
            print("CASE:", case_speed_pct, "%")
        if just_pressed("bullet_up"):
            bullet_speed_pct = min(100, bullet_speed_pct + 5)
            settings_dirty = True
            last_save_change_ms = ticks_ms()
            print("BULLET:", bullet_speed_pct, "%")
        if just_pressed("bullet_down"):
            bullet_speed_pct = max(0, bullet_speed_pct - 5)
            settings_dirty = True
            last_save_change_ms = ticks_ms()
            print("BULLET:", bullet_speed_pct, "%")

        # Save to flash once you've stopped tapping +/- for SAVE_DELAY_MS.
        if settings_dirty and ticks_diff(ticks_ms(), last_save_change_ms) >= SAVE_DELAY_MS:
            save_settings(case_speed_pct, bullet_speed_pct)
            settings_dirty = False

        # This starts the auto feeding loop:
        # This links the active reading to our predetermined thresholds
        if case_reading <= OFF_THRESHOLD:
            case_needs_feed = False
        elif case_reading > ON_THRESHOLD:
            case_needs_feed = True
        if bullet_reading <= OFF_THRESHOLD:
            bullet_needs_feed = False
        elif bullet_reading > ON_THRESHOLD:
            bullet_needs_feed = True

        # This is to toggle feeders on/off. Edge check and flips once per press
        if just_pressed("case_auto_btn"):
            case_auto = not case_auto
            print("Case Auto:", case_auto)
        if just_pressed("bullet_auto_btn"):
            bullet_auto = not bullet_auto
            print("Bullet Auto:", bullet_auto)

        # Here ends the auto feeding code:
        # Links the conditions that could start the motor to its settings.
        # Yellow (low) keeps running; Red (empty) stops AUTO mode on that feeder
        # until latch_reset is pressed. Manual Feed still works to jog/clear jams.
        case_should_run = (case_auto and case_needs_feed and not case_empty) or case_feed
        if case_should_run:
            set_pct(case_motor, case_speed_pct)
        else:
            set_pct(case_motor, 0)
        bullet_should_run = (bullet_auto and bullet_needs_feed and not bullet_empty) or bullet_feed
        if bullet_should_run:
            set_pct(bullet_motor, bullet_speed_pct)
        else:
            set_pct(bullet_motor, 0)

        # Latch reset:
        if just_pressed("latch_reset"):
            reset_latches()

        red_active = case_empty or bullet_empty
        yellow_active = case_low or bullet_low

        # warning and caution LED trip (Red replaces Yellow):
        if red_active:
            red_led.on()
            yellow_led.off()
        elif yellow_active:
            yellow_led.on()
            red_led.off()
        else:
            yellow_led.off()
            red_led.off()

        # Optional buzzer:
        # Audible warning (Red takes priority over Yellow)
        buzzer_allowed = BUZZER_ENABLED and (buttons["buzzer_enable"].value() == 0)

        if buzzer_allowed and red_active:
            phase = ticks_diff(ticks_ms(), buzzer_start_ms) % RED_PERIOD_MS
            if phase < RED_ON_MS:
                buzzer.on()
            else:
                buzzer.off()
        elif buzzer_allowed and yellow_active:
            phase = ticks_diff(ticks_ms(), buzzer_start_ms) % YELLOW_PERIOD_MS
            if phase < YELLOW_ON_MS:
                buzzer.on()
            else:
                buzzer.off()
        else:
            buzzer.off()
            buzzer_start_ms = ticks_ms()

            # Check for USB serial commands from the Pi (non-blocking)
        if poll.poll(0):
            line = sys.stdin.readline().strip()
            if line == "GET_STATE":
                last_sent_state = ""  # Force a fresh STATE: push below
            elif line == "RESET_LATCH":
                reset_latches()
            elif line == "CASE_AUTO:1":
                case_auto = True
            elif line == "CASE_AUTO:0":
                case_auto = False
            elif line == "BULLET_AUTO:1":
                bullet_auto = True
            elif line == "BULLET_AUTO:0":
                bullet_auto = False
            elif line == "CASE_FEED:1":
                case_remote_feed = True
            elif line == "CASE_FEED:0":
                case_remote_feed = False
            elif line == "BULLET_FEED:1":
                bullet_remote_feed = True
            elif line == "BULLET_FEED:0":
                bullet_remote_feed = False
            elif line.startswith("CASE_SPEED:"):
                try:
                    case_speed_pct = max(0, min(100, int(line.split(":", 1)[1])))
                    settings_dirty = True
                    last_save_change_ms = ticks_ms()
                except ValueError:
                    pass
            elif line.startswith("BULLET_SPEED:"):
                try:
                    bullet_speed_pct = max(0, min(100, int(line.split(":", 1)[1])))
                    settings_dirty = True
                    last_save_change_ms = ticks_ms()
                except ValueError:
                    pass

        # Push state to the Pi ONLY when something changed
        state_json = get_state_json()
        if state_json != last_sent_state:
            print("STATE:" + state_json)
            last_sent_state = state_json
        # Always have a sleep of some form. You dont want your program running at full tilt
        # Be nice to your computers so they will be nice to you
        sleep_ms(20)
except KeyboardInterrupt:
    print("Stopped.")
finally:
    # Flush any unsaved speed tweak if you stop the script before the 2s delay.
    if settings_dirty:
        save_settings(case_speed_pct, bullet_speed_pct)
    set_pct(case_motor, 0)
    set_pct(bullet_motor, 0)
    case_motor.deinit()
    bullet_motor.deinit()
    yellow_led.off()
    red_led.off()
    buzzer.off()
    print("Outputs safely off.")
