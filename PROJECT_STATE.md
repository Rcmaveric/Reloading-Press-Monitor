# Project State — Reloading-Press-Monitor

*Last updated: 2026-12-26*

## 1. Completed
- **Dual-Channel Feeder Controller (`Micro_Controller_Files/Motor Control/main.py`):**
  - Persistent motor speeds saved to Pico flash (`feeder_settings.json`, `SAVE_DELAY_MS = 2_000` delayed write + `finally:` flush).
  - Two-stage LDR break-beam watchdog: **Yellow (`low`)** keeps Auto running, slow buzzer chirp, auto-clears on refill; **Red (`empty`)** replaces Yellow, faster buzzer pulse, shuts down Auto, stays latched until reset (manual Feed still works to jog/clear jams).
  - Optional active buzzer (`GP21`) with hardware mute toggle (`GP13`).
  - Non-blocking USB serial (`select.poll()`) pushing `STATE:{...}` JSON on change.
- **Powder Level Sensor & Alarm (`Micro_Controller_Files/Powder Level/main.py`):**
  - `HC-SR04` ultrasonic sensor via logic level shifter (`TRIG = GP16`, `ECHO = GP17`), 1 ping every `60 ms`, rolling 5-sample average, `MAX_VALID_CM = 20.0` + `OUT_OF_RANGE_MS = 500` Blue fault state.
  - `HW-478` RGB LED with external resistors (`B = GP18`, `R = GP19`, `G = GP20`; tuned Yellow = `(0.8, 0.6, 0.0)`, `Pin.OUT, value=0` cleanup after `.deinit()`).
  - Active buzzer (`GP27`) with double-beep caution on Yellow and delayed latched Red warning, mute toggle (`GP13`), `KY-004` reset button (`GP12`), hysteresis (`HYST_PCT = 3`), persistent `powder_settings.json`, Nathan Darnell credit.
  - Non-blocking USB serial (`STATE:` + `GET_STATE` / `RESET_LATCH`) wired into NiceGUI's vertical **Powder Level** gauge and **Low Powder** button (Green / Amber / Red / Blue fault).
- **Powered Hub, Dual Autofocus Webcams & Full-Rig Benchmark (Passed!):**
  - 2,500 mA powered USB hub running all **3 Picos** (`7ab473762aeb446f`, `e665983523915d36`, `e665983523643436`) + **2× `onn` USB 2.0 webcams** simultaneously (`throttled=0x0`, zero USB errors).
  - `modules/camera_tools.py`: Switched discovery to `/dev/v4l/by-path/` (handles identical `SN0001` webcams), added `MJPG` (`640×480 @ 30 fps`) for USB 2.0 bandwidth, and forced `CAP_PROP_SATURATION = 64` (fixes webcam defaulting to grayscale).
  - `modules/camera_preview_card.py`: Bumped live preview timer from `0.1 s` (`10 fps`) to `0.05 s` (`20 fps`).
  - Live Pi 4 load at `20 fps` preview + 3 Picos: **`34.1%` CPU (`65.9%` idle), `1.3 GiB` RAM used / `2.4 GiB` free, `37.9 °C`, `0 B` swap, `throttled=0x0`**.
- **Full Repo Audit & Polish:**
  - Permanent CSV header fix: added `normalize_key()` in `modules/inventory_form.py`.
  - Fixed Settings tab labels (`Recipes`, `Reloading Log`), fallback window title (`Reloading Press Monitor`), About text, snapshot folder (`~/Pictures/Reloading_Press_Monitor`), stale comments, and silenced leftover debug `print()`s in `modules/csv_editor.py`.
  - Renamed `SerialCounterBridge` → `PicoSerialBridge` in `modules/serial_bridge.py` (with backward-compatible alias).
  - Audited and polished `README.md` (with Safety Warning & Disclaimer + Nathan Darnell credit), `PROJECT_STATE.md`, `Micro_Controller_Files/Wiring.md`, all 3 `description.md` files, `Archived_GUIs/README.md`, and renamed `Working_Sensors_RPI/README.MD` → `README.md`.

## 2. Current Blockers
- None blocking current bench operation.
- Remember to upload updated `Counter/main.py` (falling-edge reset fix) to `7ab473762aeb446f` and `Powder Level/main.py` to `e665983523643436` if not already flashed after the last edits.

## 3. Next Steps
1. **Pico settings inside GUI Settings:** Expose Feeder and Powder Level settings (`powder_settings.json`, `feeder_settings.json`, thresholds, calibration) in the NiceGUI Settings dialog (plus optional GUI Silence button and `SET_CONFIG:{...}` serial command).
2. **Enhanced Counter Pico:** Build & test `LM393` IR drop counter (`Pin.IRQ_FALLING`), LDR primer watchdog, Extend/Retract limit switches (vibrator pulse on retract + mid-stroke binding timer), manual Buzz Primer/Powder buttons, and 20×4 LCD.
3. **Enhanced Counter GUI integration:** Wire `Low Primers`, `Binding`, IR drop count, and Buzz Primer / Buzz Powder buttons into the NiceGUI dashboard.
4. **Production readiness & polish:**
   - Switch test timings to production values (`LOW_MS = 120_000`, `EMPTY_MS = 300_000`, `RED_ALARM_MS = 10_000–30_000`).
   - Pico optimization pass: measure RAM (`gc.mem_free()`), flash (`os.statvfs("/")`), and loop time (`ticks_us()`), trim temporary `print()`s.
   - Future hardware: `VL6180X`/`VL53L0X` ToF laser sensor + OLED + joystick menu for Powder Level; 5-way digital joystick idea for Motor Controller; screw-terminal breakout boards.
   - Optional doc sync: copy generic **Section 9 (NiceGUI Basics Cheat-Sheet)** from `LEARNING_NOTES.md` into `Gipsy_Lab/LEARNING_NOTES.md`.
