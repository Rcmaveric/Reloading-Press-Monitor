# Project State — Reloading-Press-Monitor

*Last updated: 2026-12-26*

## 1. Completed
- **Dual-channel Feeder Controller firmware (`Micro_Controller_Files/Motor Control/main.py`):**
  - Renamed from generic `Gipsy_Lab` version (`case_*` / `bullet_*`, `feeder_settings.json`).
  - Persistent motor speeds saved to Pico flash (`SAVE_DELAY_MS = 2_000` delayed write + `finally:` flush).
  - Two-stage LDR break-beam watchdog: **Yellow (`low`)** keeps Auto running, slow buzzer chirp, auto-clears on refill; **Red (`empty`)** replaces Yellow, faster buzzer pulse, shuts down Auto, stays latched until reset (manual Feed still works to jog/clear jams).
  - Optional active buzzer on `GP21` with physical mute toggle on `GP13` (`buzzer_enable`).
  - Non-blocking USB serial (`select.poll()`) pushing `STATE:{...}` JSON on change and accepting `GET_STATE`, `RESET_LATCH`, `CASE_SPEED:`/`BULLET_SPEED:`, `CASE_AUTO:`/`BULLET_AUTO:`, `CASE_FEED:`/`BULLET_FEED:`.
- **Full NiceGUI Dashboard Integration (`main.py`, `modules/`):**
  - `modules/slider_card.py`: Functional Case/Bullet Feeder cards with `step=5` slider (matches breadboard `+5%`/`-5%`), `Auto` toggle, momentary press-and-hold `Feed` button (mouse + tablet touch safety events), and `(set_speed, set_auto)` remote-control closures.
  - `modules/image_panel.py`: Renamed to `Case Feeder` / `Bullet Feeder`, wired callbacks, returns `slider_controls` dict.
  - `modules/serial_bridge.py`: Added `on_state`, optional `serial_number` matching, thread-locked `GET_STATE` on connect, and safe JSON dict parsing.
  - `modules/widgets.py` & `modules/dashboard.py`: 3-state `status_button()` (Green `ok`, auto-clearing Amber `low`, latched Red `empty`) with Pico as single source of truth; `build_dashboard()` now returns `(set_counter_display, warning_setters)`.
  - `main.py`: Runs **both** Picos simultaneously by USB serial number (`COUNTER_PICO_SN = "7ab473762aeb446f"`, `FEEDER_PICO_SN = "e665983523915d36"`), anti-ping-pong sends, `feeder_state.copy()` sync.
- **Full Hardware Bench Test Passed (4/4):**
  - Primer Cam (Etron USB2.0) + Powder Cam (PLX Endoscope) both streaming `480×640×3` with zero USB errors.
  - Counter Pico + Feeder Pico both verified live with NiceGUI dashboard.
- **Repo Organization & Docs:**
  - Renamed `Micro_Controler_Files/` → `Micro_Controller_Files/`.
  - Removed unused `data/inventory.csv` and `data/spares.csv` (verified zero stale references).
  - Updated `README.md`, `Micro_Controller_Files/Motor Control/discription.md`, added `Archived_GUIs/README.md` and `Working_Sensors_RPI/README.MD`, and added **Section 9: NiceGUI Basics Cheat-Sheet** to `LEARNING_NOTES.md`.
  - Fixed `Counter/main.py` physical reset button edge check (`1 -> 0` falling edge for active-low `PULL_UP`) and comments.
- **Recipe Auto-fill fix (`data/Cartridge_Recipe.csv`):** Aligned header row casing/spaces with `data/Reloading_Log.csv` (band-aid fix; permanent header normalizer planned for `modules/inventory_form.py`).
- **Powder Level Sensor complete & integrated into GUI (`Micro_Controller_Files/Powder Level/main.py`):**
  - `HC-SR04` ultrasonic sensor through logic level shifter (`TRIG = GP16`, `ECHO = GP17`), 1 ping per `60 ms` rolling 5-sample average, `MAX_VALID_CM = 20.0` + `OUT_OF_RANGE_MS = 500` Blue fault detection (ignores wall/ceiling echoes, pauses alarms/timers when lid is open).
  - `HW-478` RGB LED with external current-limiting resistors (`B = GP18`, `R = GP19`, `G = GP20`; tuned Yellow = `set_rgb(0.8, 0.6, 0.0)`, plus `Pin(gp, Pin.OUT, value=0)` in `finally:` after `pwm.deinit()`).
  - `GP27` active buzzer (2 beeps entering Yellow; steady latched alarm after `RED_ALARM_MS` in Red), `GP13` mute toggle, `GP12` `KY-004` reset button, hysteresis (`HYST_PCT = 3`), persistent `powder_settings.json`, Nathan Darnell credit.
  - Non-blocking USB serial (`select.poll()`) pushing `STATE:{"powder_pct":...,"powder_zone":...,"powder_alarm":...,"powder_muted":...}` and accepting `GET_STATE` / `RESET_LATCH`.
  - Wired into NiceGUI: `POWDER_PICO_SN = "e665983523643436"`, `progress_card()` now returns `set_value` (`"Powder Level"`, vertical rotated tank bar `size="48px"`, `w-40 -rotate-90 rounded`), `STATUS_COLORS` adds `"fault"` (Blue), and clicking `Low Powder` sends `RESET_LATCH` to the Powder Pico.
  - Added `Micro_Controller_Files/Powder Level/description.md`.
- **Safety Disclaimer added to `README.md`:** Prominent operator-assistance-only / active supervision / AS-IS warning at the top of `README.md` + Nathan Darnell credit link.

## 2. Current Blockers
- None blocking current bench operation.
- Minor note: `Counter` Pico needed a hard reset (`RUN`) once after REPL/MicroPico was disconnected so `main.py` started running again.
- Remember to upload the updated `Micro_Controller_Files/Counter/main.py` (reset falling-edge fix) to the Counter Pico next time it's plugged into MicroPico.
- Remember to upload the updated `Micro_Controller_Files/Powder Level/main.py` (now with USB serial `STATE:` + `GET_STATE`/`RESET_LATCH`) to the Powder Level Pico (`e665983523643436`) before testing all 3 Picos together.

## 3. Next Steps (Tomorrow's Agenda)
1. **Complete file audit:** Review all `README.md` / `description.md` files and notes for clarity and accuracy; review all Python files for recommendations, suggestions, and naming consistency.
2. **Pico settings inside GUI Settings:** Expose Feeder and Powder Level settings (`powder_settings.json`, `feeder_settings.json`, thresholds, calibration) in the NiceGUI Settings dialog (plus optional GUI Silence button).
3. **Enhanced Counter Pico:** Build & test `LM393` IR drop counter (`Pin.IRQ_FALLING`), LDR primer watchdog, Extend/Retract limit switches (vibrator pulse on retract + mid-stroke binding timer), manual Buzz Primer/Powder buttons, and 20×4 LCD.
4. **Enhanced Counter GUI integration:** Wire `Low Primers`, `Binding`, IR drop count, and Buzz Primer / Buzz Powder buttons into the NiceGUI dashboard.
5. **Production readiness & polish:**
   - Upload updated `Counter/main.py` (`7ab473762aeb446f`) and `Powder Level/main.py` (`e665983523643436`).
   - Switch test timings to production values (`LOW_MS = 120_000`, `EMPTY_MS = 300_000`, `RED_ALARM_MS = 10_000–30_000`).
   - Optimization pass: measure Pico RAM (`gc.mem_free()`), flash (`os.statvfs("/")`), and loop timing (`ticks_us()`), trim temporary `print()` statements.
   - Add permanent `normalize_key()` CSV header fix in `modules/inventory_form.py`.
   - Future hardware: `VL6180X`/`VL53L0X` ToF sensor + OLED + joystick menu for Powder Level; 5-way digital joystick idea for Motor Controller; powered USB hub stability test & screw-terminal breakout boards; optional `LEARNING_NOTES.md` Section 9 sync to `Gipsy_Lab`.
