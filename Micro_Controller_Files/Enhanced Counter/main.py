import json
import os
import select
import sys
from machine import Pin, I2C, ADC, reset
from time import ticks_ms, ticks_diff, sleep_ms
from lcd_2004 import I2cLcd

# --- Persistent Feature Settings (stored on Pico flash!) ---
# Presets (edit counter_settings.json, then reset the Pico):
#   Basic Counter:   all false
#   Turret Counter:  ir=false, limits=false, primer_ldr=true, vibrators=true
#   IR + Vibrators:  ir=true,  limits=false, primer_ldr=true, vibrators=true
#   Enhanced / Prog: all true
SETTINGS_FILE = "counter_settings.json"
DEFAULT_SETTINGS = {
    "use_ir_drop_sensor": False,   # True = KY-032 IRQ (GP16), False = manual button (GP8)
    "use_limit_switches": False,  # True = Extend/Retract limits + binding + retract pulse
    "use_primer_ldr": False,       # True = Primer LDR watchdog + Low/Empty alerts
    "use_vibrators": False,        # True = Primer/Powder vibrators + Buzz buttons
}


def load_settings():
    """Load counter feature toggles from flash, creating defaults if missing."""
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return DEFAULT_SETTINGS.copy()
        result = DEFAULT_SETTINGS.copy()
        for key in DEFAULT_SETTINGS:
            val = data.get(key)
            # Exact bool check so 0/1 or strings can't sneak in as toggles.
            if type(val) is bool:
                result[key] = val
        return result
    except (OSError, ValueError):
        # First boot (file missing) or corrupted JSON -> write safe defaults.
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()


def save_settings(new_cfg):
    """Save feature toggles atomically via temp file + os.rename()."""
    temp_file = SETTINGS_FILE + ".tmp"
    try:
        with open(temp_file, "w") as f:
            json.dump(new_cfg, f)
        os.rename(temp_file, SETTINGS_FILE)
        print("Settings saved:", new_cfg)
    except OSError as error:
        print("Could not save settings:", error)


cfg = load_settings()
USE_IR_DROP_SENSOR = cfg["use_ir_drop_sensor"]
USE_LIMIT_SWITCHES = cfg["use_limit_switches"]
USE_PRIMER_LDR     = cfg["use_primer_ldr"]
USE_VIBRATORS      = cfg["use_vibrators"]
USE_ALARMS         = USE_PRIMER_LDR or USE_LIMIT_SWITCHES
print("Loaded counter settings:", cfg)

# Hardware pins (matching Wiring.md §2)

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000)
lcd = I2cLcd(i2c, addr=0x27, rows=4, cols=20)
buzzer = Pin(21, Pin.OUT, value=0)    if USE_ALARMS else None
latch_reset_btn = Pin(14, Pin.IN, Pin.PULL_UP) if USE_ALARMS else None
mute_sw = Pin(13, Pin.IN, Pin.PULL_UP) if USE_ALARMS else None
count_reset_btn = Pin(17, Pin.IN, Pin.PULL_UP)
primer_ldr = ADC(Pin(26)) if USE_PRIMER_LDR else None
primer_vib = Pin(2, Pin.OUT, value=0) if USE_VIBRATORS else None  # Swap to PWM(freq=1000) later if needed
powder_vib = Pin(3, Pin.OUT, value=0) if USE_VIBRATORS else None  # Swap to PWM(freq=1000) later if needed
buzz_primer_btn = Pin(10, Pin.IN, Pin.PULL_UP) if USE_VIBRATORS else None # Manual hold
buzz_powder_btn = Pin(11, Pin.IN, Pin.PULL_UP) if USE_VIBRATORS else None # Manual hold
extend_btn = Pin(6, Pin.IN, Pin.PULL_UP) if USE_LIMIT_SWITCHES else None # Active-low limit sim
retract_btn = Pin(7, Pin.IN, Pin.PULL_UP) if USE_LIMIT_SWITCHES else None # Active-low limit sim
ir_pin = Pin(16, Pin.IN, Pin.PULL_UP) if USE_IR_DROP_SENSOR else None # KY-032 drop sensor
manual_count_btn = Pin(8, Pin.IN, Pin.PULL_UP) if not USE_IR_DROP_SENSOR else None

# Constants
DEBOUNCE_MS = 200  # Still fast enough for 5 rounds/sec!
VIB_PULSE_MS = 300    # Auto vibrator pulse on retract
BIND_MS      = 4_000  # TEST VALUE (raise to 10_000-15_000 for press use!)

count = 0
last_ir_ms = 0

# Primer LDR hysteresis (dark = full, light = low)
PRIMER_LIGHT_THRESHOLD = 28_000   # Above this = light leaking through (low)
PRIMER_DARK_THRESHOLD  = 22_000   # Below this = dark (primers blocking light)

PRIMER_LOW_MS   = 3_000   # TEST VALUE (raise for press use!)
PRIMER_EMPTY_MS = 6_000   # TEST VALUE (raise for press use!)

YELLOW_PERIOD_MS = 2_000
YELLOW_ON_MS     = 100
RED_PERIOD_MS    = 500
RED_ON_MS        = 200

def on_drop(pin):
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
    if text != last_lines[row]:
        lcd.write_line(row, text)
        last_lines[row] = text

# Helpers
last_retract     = retract_btn.value()     if USE_LIMIT_SWITCHES else 1
last_count_reset = count_reset_btn.value()
last_latch_reset = latch_reset_btn.value() if USE_ALARMS else 1

vib_pulse_active = False
vib_pulse_start_ms = ticks_ms()
stroke_start_ms = ticks_ms()
binding = False

primer_sees_light = False
primer_light_ms = ticks_ms()
primer_low = False      # Auto-clears when dark again
primer_empty = False    # Latched until latch_reset
buzzer_start_ms = ticks_ms()

remote_buzz_primer = False
remote_buzz_powder = False
last_sent_state = ""

poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

last_manual_val = manual_count_btn.value() if not USE_IR_DROP_SENSOR else 1

last_count_for_vib = count

def get_state_json():
    return json.dumps({
        "count": count,
        "primer_low": int(primer_low),
        "primer_empty": int(primer_empty),
        "binding": int(binding),
        "muted": int(mute_sw.value() != 0) if USE_ALARMS else 0,
    })

try:
    while True:
        now = ticks_ms()
        if not USE_IR_DROP_SENSOR:
            cur_manual = manual_count_btn.value()
            if last_manual_val == 1 and cur_manual == 0:
                count += 1
            last_manual_val = cur_manual
        # Primer watchdog
        if USE_PRIMER_LDR:
            ldr_val = primer_ldr.read_u16()
            if ldr_val >= PRIMER_LIGHT_THRESHOLD:
                primer_sees_light = True
            elif ldr_val <= PRIMER_DARK_THRESHOLD:
                primer_sees_light = False

            if primer_sees_light:
                elapsed = ticks_diff(now, primer_light_ms)
                if not primer_low and elapsed >= PRIMER_LOW_MS:
                    primer_low = True
                    print("PRIMER LOW")
                if not primer_empty and elapsed >= PRIMER_EMPTY_MS:
                    primer_empty = True
                    print("PRIMER EMPTY")
            else:
                primer_light_ms = now
                if primer_low and not primer_empty:
                    primer_low = False
                    print("PRIMER LOW cleared")
        # Main Functions  
        ext_val = 1
        ret_val = 1
        if USE_LIMIT_SWITCHES:
            ext_val = extend_btn.value()      # 0 = pressed/closed, 1 = open
            ret_val = retract_btn.value()     # 0 = pressed/closed, 1 = open

            # 1. Auto vibrator pulse on RETRACT press (falling edge 1 -> 0)
            if last_retract == 1 and ret_val == 0:
                vib_pulse_active = True
                vib_pulse_start_ms = now
            last_retract = ret_val

            # 2. Mid-stroke Binding timer (runs ONLY when BOTH limits are open!)
            if ext_val == 1 and ret_val == 1:
                if not binding and ticks_diff(now, stroke_start_ms) >= BIND_MS:
                    binding = True
                    print("BINDING!")
            else:
                stroke_start_ms = now  # Safely parked at Extend or Retract

        if USE_VIBRATORS and not USE_LIMIT_SWITCHES:
            if count > last_count_for_vib:
                vib_pulse_active = True
                vib_pulse_start_ms = now
            last_count_for_vib = count

        if vib_pulse_active and ticks_diff(now, vib_pulse_start_ms) >= VIB_PULSE_MS:
            vib_pulse_active = False
        # 3. Vibrator outputs (auto pulse OR manual hold)
        primer_on = False
        powder_on = False
        if USE_VIBRATORS:
            primer_on = vib_pulse_active or (buzz_primer_btn.value() == 0) or remote_buzz_primer
            powder_on = vib_pulse_active or (buzz_powder_btn.value() == 0) or remote_buzz_powder
            primer_vib.value(1 if primer_on else 0)
            powder_vib.value(1 if powder_on else 0)

        # 4. Reset buttons (falling edges)
        current_count_reset = count_reset_btn.value()
        if last_count_reset == 1 and current_count_reset == 0:
            count = 0
        last_count_reset = current_count_reset

        sound_allowed = True
        if USE_ALARMS:
            current_latch_reset = latch_reset_btn.value()
            if last_latch_reset == 1 and current_latch_reset == 0:
                binding = False
                stroke_start_ms = now
                primer_low = False
                primer_empty = False
                primer_light_ms = now
            last_latch_reset = current_latch_reset

            # Buzzer section
            sound_allowed = (mute_sw.value() == 0)  # Flip to == 1 if backwards
            red_active = binding or primer_empty
            if sound_allowed and red_active:
                phase = ticks_diff(now, buzzer_start_ms) % RED_PERIOD_MS
                buzzer.value(1 if phase < RED_ON_MS else 0)
            elif sound_allowed and primer_low:
                phase = ticks_diff(now, buzzer_start_ms) % YELLOW_PERIOD_MS
                buzzer.value(1 if phase < YELLOW_ON_MS else 0)
            else:
                buzzer.off()
                buzzer_start_ms = now

        # 5. Update LCD (only changed lines redraw!)
        if binding:
            status = "CAUTION: BINDING!"
        elif primer_empty:
            status = "CAUTION:PRIMER EMPTY"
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

        # USB Communications:
        if poll.poll(0):
            cmd = sys.stdin.readline().strip()
            if cmd == "GET_STATE":
                last_sent_state = ""
            elif cmd == "RESET":
                count = 0
            elif cmd == "RESET_LATCH":
                binding = False
                primer_low = False
                primer_empty = False
                stroke_start_ms = now
                primer_light_ms = now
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
                # Save toggles from GUI Settings and auto-reboot so new pins apply.
                try:
                    incoming = json.loads(cmd[11:])
                    if isinstance(incoming, dict):
                        updated = cfg.copy()
                        for key in DEFAULT_SETTINGS:
                            if type(incoming.get(key)) is bool:
                                updated[key] = incoming[key]
                        save_settings(updated)
                        cfg = updated
                        print("CONFIG_SAVED - rebooting Pico to apply")
                        sleep_ms(150)
                        reset()
                except ValueError:
                    pass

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