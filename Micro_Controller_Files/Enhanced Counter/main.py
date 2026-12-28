import json
import os
import select
import sys
from machine import Pin, I2C, ADC, reset
from time import ticks_ms, ticks_diff, sleep_ms
from lcd_2004 import I2cLcd

# =============================================================================
# CONFIGURATION & SETTINGS
# Presets (edit counter_settings.json or push via GUI Settings):
#   Basic Counter:   all use_* false
#   Turret Counter:  ir=false, limits=false, primer_ldr=true, vibrators=true
#   IR + Vibrators:  ir=true,  limits=false, primer_ldr=true, vibrators=true
#   Enhanced / Prog: all use_* true
# =============================================================================

SETTINGS_FILE = "counter_settings.json"
DEFAULT_SETTINGS = {
    "use_ir_drop_sensor": False,   # True = KY-032 IRQ (GP16), False = manual button (GP8)
    "use_limit_switches": False,   # True = Extend/Retract limits + binding + retract pulse
    "use_primer_ldr": False,       # True = Primer LDR watchdog + Low/Empty alerts
    "use_vibrators": False,        # True = Primer/Powder vibrators + Buzz buttons
    "vib_pulse_ms": 300,           # Auto vibrator pulse duration (ms)
    "bind_s": 4,                   # Test: 4s | Operational: 10–15s
    "primer_low_s": 3,             # Test: 3s | Operational: 60–120s
    "primer_empty_s": 6,           # Test: 6s | Operational: 120–240s
}

TOGGLE_KEYS = (
    "use_ir_drop_sensor",
    "use_limit_switches",
    "use_primer_ldr",
    "use_vibrators",
)
TIMING_KEYS = ("vib_pulse_ms", "bind_s", "primer_low_s", "primer_empty_s")

# Drop sensor debounce (200 ms = up to 5 rounds/sec, filters bounce/chatter)
DEBOUNCE_MS = 200

# Primer LDR hysteresis (dark = primers blocking light / full, light = low)
PRIMER_LIGHT_THRESHOLD = 28_000  # Above this = light leaking through (low)
PRIMER_DARK_THRESHOLD = 22_000   # Below this = dark (primers blocking light)

# Audible warning cadence (active-high buzzer)
YELLOW_PERIOD_MS = 2_000  # 1 chirp every 2 seconds
YELLOW_ON_MS = 100        # chirp length
RED_PERIOD_MS = 500       # fast pulse: 2 beeps per second
RED_ON_MS = 200           # beep length

# Pin assignments (kept in one spot so swaps are easy)
LCD_SDA_PIN = 4
LCD_SCL_PIN = 5
LCD_ADDR = 0x27

COUNT_RESET_PIN = 17
MANUAL_COUNT_PIN = 8
IR_DROP_PIN = 16

BUZZER_PIN = 21
LATCH_RESET_PIN = 14
MUTE_SW_PIN = 13

PRIMER_LDR_PIN = 26

PRIMER_VIB_PIN = 2   # Swap to PWM(freq=1000) later if needed
POWDER_VIB_PIN = 3   # Swap to PWM(freq=1000) later if needed
BUZZ_PRIMER_PIN = 10
BUZZ_POWDER_PIN = 11

EXTEND_LIMIT_PIN = 6
RETRACT_LIMIT_PIN = 7


# =============================================================================
# SETTINGS HELPERS
# =============================================================================

def timings_valid(candidate):
    """Validate numeric timing bounds & ordering (low < empty)."""
    vib = candidate["vib_pulse_ms"]
    bind = candidate["bind_s"]
    p_low = candidate["primer_low_s"]
    p_empty = candidate["primer_empty_s"]
    return (
        type(vib) in (int, float) and vib >= 50
        and type(bind) in (int, float) and bind >= 1
        and type(p_low) in (int, float) and p_low >= 1
        and type(p_empty) in (int, float) and p_empty > p_low
    )


def save_settings(new_cfg):
    """Save counter config atomically via temp file + os.rename()."""
    temp_file = SETTINGS_FILE + ".tmp"
    try:
        with open(temp_file, "w") as f:
            json.dump(new_cfg, f)
        os.rename(temp_file, SETTINGS_FILE)
        print("Settings saved:", new_cfg)
    except OSError as error:
        print("Could not save settings:", error)


def load_settings():
    """Load counter toggles & timings from flash, creating defaults if missing."""
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return DEFAULT_SETTINGS.copy()
        result = DEFAULT_SETTINGS.copy()
        for key in TOGGLE_KEYS:
            val = data.get(key)
            # Exact bool check so 0/1 or strings can't sneak in as toggles.
            if type(val) is bool:
                result[key] = val
        for key in TIMING_KEYS:
            val = data.get(key)
            if type(val) in (int, float):
                result[key] = val
        if not timings_valid(result):
            for key in TIMING_KEYS:
                result[key] = DEFAULT_SETTINGS[key]
        return result
    except (OSError, ValueError):
        # First boot (file missing) or corrupted JSON -> write safe defaults.
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()


cfg = load_settings()
USE_IR_DROP_SENSOR = cfg["use_ir_drop_sensor"]
USE_LIMIT_SWITCHES = cfg["use_limit_switches"]
USE_PRIMER_LDR = cfg["use_primer_ldr"]
USE_VIBRATORS = cfg["use_vibrators"]
USE_ALARMS = USE_PRIMER_LDR or USE_LIMIT_SWITCHES
print("Loaded counter settings:", cfg)


# =============================================================================
# CONDITIONAL PIN INITIALIZATION
# Disabled modules never touch their GPIOs (matches Motor Control V2).
# =============================================================================

# Always-on LCD and Count Reset
i2c = I2C(0, sda=Pin(LCD_SDA_PIN), scl=Pin(LCD_SCL_PIN), freq=400_000)
lcd = I2cLcd(i2c, addr=LCD_ADDR, rows=4, cols=20)
count_reset_btn = Pin(COUNT_RESET_PIN, Pin.IN, Pin.PULL_UP)

# Drop counting (IR break-beam/KY-032 OR manual button)
ir_pin = Pin(IR_DROP_PIN, Pin.IN, Pin.PULL_UP) if USE_IR_DROP_SENSOR else None
manual_count_btn = Pin(MANUAL_COUNT_PIN, Pin.IN, Pin.PULL_UP) if not USE_IR_DROP_SENSOR else None

# Shared alarm hardware (active whenever Primer LDR or Limit Switches are enabled)
buzzer = Pin(BUZZER_PIN, Pin.OUT, value=0) if USE_ALARMS else None
latch_reset_btn = Pin(LATCH_RESET_PIN, Pin.IN, Pin.PULL_UP) if USE_ALARMS else None
mute_sw = Pin(MUTE_SW_PIN, Pin.IN, Pin.PULL_UP) if USE_ALARMS else None

# Optional sensor & actuator modules
primer_ldr = ADC(Pin(PRIMER_LDR_PIN)) if USE_PRIMER_LDR else None
primer_vib = Pin(PRIMER_VIB_PIN, Pin.OUT, value=0) if USE_VIBRATORS else None
powder_vib = Pin(POWDER_VIB_PIN, Pin.OUT, value=0) if USE_VIBRATORS else None
buzz_primer_btn = Pin(BUZZ_PRIMER_PIN, Pin.IN, Pin.PULL_UP) if USE_VIBRATORS else None
buzz_powder_btn = Pin(BUZZ_POWDER_PIN, Pin.IN, Pin.PULL_UP) if USE_VIBRATORS else None
extend_btn = Pin(EXTEND_LIMIT_PIN, Pin.IN, Pin.PULL_UP) if USE_LIMIT_SWITCHES else None
retract_btn = Pin(RETRACT_LIMIT_PIN, Pin.IN, Pin.PULL_UP) if USE_LIMIT_SWITCHES else None


# =============================================================================
# HARDWARE & STATE HELPERS
# =============================================================================

count = 0
last_ir_ms = 0


def on_drop(pin):
    """IRQ handler for KY-032 / IR drop sensor with bounce re-arm lockout."""
    global count, last_ir_ms
    now = ticks_ms()
    if ticks_diff(now, last_ir_ms) >= DEBOUNCE_MS:
        if pin.value() == 0:
            count += 1
    last_ir_ms = now  # Re-arms lockout if the edge chatters while passing


if USE_IR_DROP_SENSOR:
    ir_pin.irq(handler=on_drop, trigger=Pin.IRQ_FALLING, hard=False)

last_lines = ["", "", "", ""]


def draw_line(row, text):
    """Write an LCD row only when its text changed (prevents flicker/lag)."""
    if text != last_lines[row]:
        lcd.write_line(row, text)
        last_lines[row] = text


# Non-blocking USB serial reader (same pattern as Motor Control / Powder Level)
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)


# =============================================================================
# INITIAL RUNTIME STATE
# =============================================================================

last_retract = retract_btn.value() if USE_LIMIT_SWITCHES else 1
last_count_reset = count_reset_btn.value()
last_latch_reset = latch_reset_btn.value() if USE_ALARMS else 1
last_manual_val = manual_count_btn.value() if not USE_IR_DROP_SENSOR else 1

vib_pulse_active = False
vib_pulse_start_ms = ticks_ms()
last_count_for_vib = count

stroke_start_ms = ticks_ms()
binding = False
binding_acked = False

primer_sees_light = False
primer_light_ms = ticks_ms()
primer_low = False      # Auto-clears when dark again
primer_empty = False    # Latched until cleared via Reset after refilling
primer_acked = False

buzzer_start_ms = ticks_ms()
remote_buzz_primer = False
remote_buzz_powder = False
last_sent_state = ""


def handle_reset_or_ack(now, ext_val, ret_val):
    """Two-stage Master Caution Reset evaluated independently per fault.

    - Still faulted & unacked -> Acknowledge (silence THAT fault's buzzer,
      keep its latch & LCD warning ON).
    - Cleared condition -> Clear THAT fault's latch & Ack flag.
    - Yellow-only / normal -> Clear Yellow & restart timer.
    """
    global binding, binding_acked, stroke_start_ms
    global primer_low, primer_empty, primer_acked, primer_light_ms

    # 1. Binding (still faulted = both limit switches still open mid-stroke)
    if USE_LIMIT_SWITCHES:
        still_binding = (ext_val == 1 and ret_val == 1)
        if binding and still_binding and not binding_acked:
            binding_acked = True
            print("BINDING acknowledged (still mid-stroke!)")
        elif binding and not still_binding:
            binding = False
            binding_acked = False
            stroke_start_ms = now
            print("BINDING cleared")

    # 2. Primer watchdog (still faulted = LDR still seeing light)
    if USE_PRIMER_LDR:
        if primer_empty and primer_sees_light and not primer_acked:
            primer_acked = True
            print("PRIMER EMPTY acknowledged (still empty!)")
        elif primer_empty and not primer_sees_light:
            primer_empty = False
            primer_low = False
            primer_acked = False
            primer_light_ms = now
            print("PRIMER latch cleared")
        elif not primer_empty:
            primer_low = False
            primer_light_ms = now


def get_state_json():
    """Return current counter & alarm state as a compact JSON string."""
    return json.dumps({
        "count": count,
        "primer_low": int(primer_low),
        "primer_empty": int(primer_empty),
        "primer_acked": int(primer_acked),
        "binding": int(binding),
        "binding_acked": int(binding_acked),
        "muted": int(mute_sw.value() != 0) if USE_ALARMS else 0,
    })


# =============================================================================
# MAIN LOOP
# =============================================================================

try:
    while True:
        now = ticks_ms()

        # ----- Drop Counting (manual button fallback when IR disabled) -----
        if not USE_IR_DROP_SENSOR:
            cur_manual = manual_count_btn.value()
            if last_manual_val == 1 and cur_manual == 0:
                count += 1
            last_manual_val = cur_manual

        # ----- Primer LDR Watchdog -----
        if USE_PRIMER_LDR:
            ldr_val = primer_ldr.read_u16()
            if ldr_val >= PRIMER_LIGHT_THRESHOLD:
                primer_sees_light = True
            elif ldr_val <= PRIMER_DARK_THRESHOLD:
                primer_sees_light = False

            if primer_sees_light:
                elapsed = ticks_diff(now, primer_light_ms)
                if not primer_low and elapsed >= cfg["primer_low_s"] * 1000:
                    primer_low = True
                    print("PRIMER LOW")
                if not primer_empty and elapsed >= cfg["primer_empty_s"] * 1000:
                    primer_empty = True
                    primer_acked = False
                    print("PRIMER EMPTY")
            else:
                primer_light_ms = now
                if primer_low and not primer_empty:
                    primer_low = False
                    print("PRIMER LOW cleared")

        # ----- Limit Switches & Binding Watchdog -----
        ext_val = 1
        ret_val = 1
        if USE_LIMIT_SWITCHES:
            ext_val = extend_btn.value()      # 0 = pressed/closed, 1 = open
            ret_val = retract_btn.value()     # 0 = pressed/closed, 1 = open

            # Auto vibrator pulse on RETRACT press (falling edge 1 -> 0)
            if last_retract == 1 and ret_val == 0:
                vib_pulse_active = True
                vib_pulse_start_ms = now
            last_retract = ret_val

            # Mid-stroke Binding timer (runs ONLY when BOTH limits are open!)
            if ext_val == 1 and ret_val == 1:
                if not binding and ticks_diff(now, stroke_start_ms) >= cfg["bind_s"] * 1000:
                    binding = True
                    binding_acked = False
                    print("BINDING!")
            else:
                stroke_start_ms = now  # Safely parked at Extend or Retract

        # ----- Vibrators (pulse on retract OR on count increase if no limits) -----
        if USE_VIBRATORS and not USE_LIMIT_SWITCHES:
            if count > last_count_for_vib:
                vib_pulse_active = True
                vib_pulse_start_ms = now
            last_count_for_vib = count

        if vib_pulse_active and ticks_diff(now, vib_pulse_start_ms) >= cfg["vib_pulse_ms"]:
            vib_pulse_active = False

        primer_on = False
        powder_on = False
        if USE_VIBRATORS:
            primer_on = vib_pulse_active or (buzz_primer_btn.value() == 0) or remote_buzz_primer
            powder_on = vib_pulse_active or (buzz_powder_btn.value() == 0) or remote_buzz_powder
            primer_vib.value(1 if primer_on else 0)
            powder_vib.value(1 if powder_on else 0)

        # ----- Count Reset Button (falling edge) -----
        current_count_reset = count_reset_btn.value()
        if last_count_reset == 1 and current_count_reset == 0:
            count = 0
        last_count_reset = current_count_reset

        # ----- Latch Reset / Ack & Independent Buzzer -----
        sound_allowed = True
        if USE_ALARMS:
            current_latch_reset = latch_reset_btn.value()
            if last_latch_reset == 1 and current_latch_reset == 0:
                handle_reset_or_ack(now, ext_val, ret_val)
            last_latch_reset = current_latch_reset

            # Acking Binding does NOT silence Primer Low/Empty (and vice versa).
            sound_allowed = (mute_sw.value() == 0)  # Flip to == 1 if backwards
            red_buzz = (binding and not binding_acked) or (primer_empty and not primer_acked)
            yellow_buzz = primer_low and not primer_empty and not primer_acked

            if sound_allowed and red_buzz:
                phase = ticks_diff(now, buzzer_start_ms) % RED_PERIOD_MS
                buzzer.value(1 if phase < RED_ON_MS else 0)
            elif sound_allowed and yellow_buzz:
                phase = ticks_diff(now, buzzer_start_ms) % YELLOW_PERIOD_MS
                buzzer.value(1 if phase < YELLOW_ON_MS else 0)
            else:
                buzzer.off()
                buzzer_start_ms = now

        # ----- 20x4 LCD Update (only redraws changed lines) -----
        if binding:
            status = "CAUTION:BINDING[ACK]" if binding_acked else "CAUTION: BINDING!"
        elif primer_empty:
            status = "PRIMER EMPTY [ACK]" if primer_acked else "CAUTION:PRIMER EMPTY"
        elif primer_low:
            status = "WARN: PRIMER LOW"
        else:
            status = "Status: OK"

        header = "Press Monitor       " if sound_allowed else "Press Monitor   MUTE"
        vib_txt = "ON" if (primer_on or powder_on) else "OFF"
        draw_line(0, header)
        draw_line(1, f"Count: {count:04d}")
        draw_line(2, status)
        if USE_LIMIT_SWITCHES:
            draw_line(3, f"E:{1-ext_val} R:{1-ret_val} V:{vib_txt}")
        elif USE_VIBRATORS:
            src_lbl = "IR:+1" if USE_IR_DROP_SENSOR else "GP8:+1"
            draw_line(3, f"{src_lbl:8s} V:{vib_txt}")
        else:
            src_lbl = "IR:+1" if USE_IR_DROP_SENSOR else "GP8:+1"
            draw_line(3, f"{src_lbl:8s} GP17:Reset")

        # ----- Non-blocking USB Serial Commands from the Pi -----
        if poll.poll(0):
            cmd = sys.stdin.readline().strip()
            if cmd == "GET_STATE":
                last_sent_state = ""
            elif cmd == "RESET":
                count = 0
            elif cmd == "RESET_LATCH":
                if USE_ALARMS:
                    handle_reset_or_ack(now, ext_val, ret_val)
            elif cmd == "BUZZ_PRIMER:1":
                remote_buzz_primer = True
            elif cmd == "BUZZ_PRIMER:0":
                remote_buzz_primer = False
            elif cmd == "BUZZ_POWDER:1":
                remote_buzz_powder = True
            elif cmd == "BUZZ_POWDER:0":
                remote_buzz_powder = False
            elif cmd == "REBOOT":
                print("Rebooting Counter Pico...")
                sleep_ms(150)
                reset()
            elif cmd.startswith("SET_CONFIG:"):
                # Live update for timings; auto-reboot ONLY when feature toggles change.
                try:
                    incoming = json.loads(cmd[11:])
                    if isinstance(incoming, dict):
                        updated = cfg.copy()
                        for key in TOGGLE_KEYS:
                            val = incoming.get(key)
                            if type(val) is bool:
                                updated[key] = val
                        for key in TIMING_KEYS:
                            val = incoming.get(key)
                            if type(val) in (int, float):
                                updated[key] = val
                        if timings_valid(updated):
                            toggles_changed = any(
                                updated[key] != cfg[key] for key in TOGGLE_KEYS
                            )
                            save_settings(updated)
                            cfg = updated
                            if toggles_changed:
                                print("CONFIG_SAVED - rebooting Pico to apply toggles")
                                sleep_ms(150)
                                reset()
                            else:
                                print("CONFIG_SAVED:", {k: cfg[k] for k in TIMING_KEYS})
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
    if USE_IR_DROP_SENSOR:
        ir_pin.irq(handler=None)
    if USE_VIBRATORS:
        primer_vib.off()
        powder_vib.off()
    if USE_ALARMS:
        buzzer.off()
    print("Counter safely stopped.")
