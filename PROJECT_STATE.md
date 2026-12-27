# Project State — Reloading-Press-Monitor

*Last updated: 2026-12-27*

## 1. Completed
- **Enhanced Counter & Press Monitor — V2 (`Micro_Controller_Files/Enhanced Counter/main.py`):**
  - **Supersedes `Counter/` (V1, kept as legacy/archived reference).**
  - Single configurable Pico firmware driven by persistent `counter_settings.json` (auto-created on first boot, atomic `.tmp` + `os.rename()` saves, exact `type(val) is bool` validation).
  - **Conditional pin initialization:** disabled modules never touch their GPIOs (Basic preset touches only LCD `GP4/5`, `GP17` Count Reset, `GP8` Manual Count).
  - **4 tested presets:** Basic (`all false`), Turret (`LDR + Vibrators`), IR + Vibrators (`KY-032` + `LDR + Vibrators`), Enhanced / Progressive (`all true`).
  - `KY-032` 38 kHz modulated IR drop sensor (`GP16`, `Pin.IRQ_FALLING`, `DEBOUNCE_MS = 200` + re-arm on chatter), manual count button (`GP8`), Primer LDR watchdog (`GP26`, dark = full, light = low), Extend/Retract limit switches (`GP6`/`GP7`) with retract vibrator pulse & mid-stroke Binding timer, manual/remote Buzz Primer (`GP10`) & Buzz Powder (`GP11`) buttons, auto-pulse on count increase when `use_vibrators=True` and `use_limit_switches=False` (does not fire on Reset), Latch Reset (`GP14`), Mute (`GP13`), Active Buzzer (`GP21`), and change-cached 20×4 LCD UI.
  - Non-blocking USB serial (`STATE:{...}`, `GET_STATE`, `RESET`, `RESET_LATCH`, `BUZZ_PRIMER:<0|1>`, `BUZZ_POWDER:<0|1>`, `SET_CONFIG:{...}` with **auto-reboot** via `machine.reset()`, and `REBOOT`).
  - Added `Enhanced Counter/description.md` (V2) and updated `Counter/description.md` (V1 legacy).
- **Full NiceGUI Integration — All 3 Picos & All 5 Warnings Live:**
  - `modules/widgets.py`: Restored `counter_card()` `set_value` closure and added optional **Buzz Primer** / **Buzz Powder** hold buttons (mouse + tablet touch safety events).
  - `modules/dashboard.py` & `main.py`: Wired `Low Primers`, `Binding`, and **Buzz Primer / Buzz Powder** (automatically **hidden** when `counter_use_vibrators` is `False`).
  - `modules/settings_store.py` & `modules/settings_panel.py`: Added Counter V2 module toggles (default **Basic mode** — all `False` — so Restore defaults stays safe when sharing switches!) and Powder Level settings (`empty_cm`, `full_cm`, `max_valid_cm`, `yellow_pct`, `red_pct`) with range/order validation and scrollable dialog (`max-h-[85vh] overflow-y-auto`).
  - Smart `push_hardware_settings()` in `main.py`: only sends `SET_CONFIG:` to the Counter or Powder Pico when that board's settings **actually changed** (prevents unnecessary Counter reboots when editing unrelated settings like Logo or Camera name!).
  - Updated `modules/menu_bar.py` **About** dialog with accurate description and operator-assistance safety note.
- **Powder Level Sensor (`Micro_Controller_Files/Powder Level/main.py`):**
  - Replaced hardcoded `MAX_VALID_CM` with configurable `cfg["max_valid_cm"]`.
  - Added full validation inside `SET_CONFIG:` + standalone `REBOOT` command.
- **Camera Reliability Check:**
  - Added 3-attempt auto-retry + warm-up read inside `Camera.connect()` (`modules/camera_tools.py`).
  - Confirmed 6-year-old $20 USB microscope connects on attempt 1 with zero issues — proving *both* `onn` (`3938:1300`) units have flaky firmware.
- **Docs Updated:** `README.md`, `PROJECT_STATE.md`, `LEARNING_NOTES.md`, `Counter/description.md` (V1), and `Enhanced Counter/description.md` (V2).

## 2. Current Blockers
- None blocking bench operation — full 3-Pico, 5-warning, dual-camera dashboard is working end-to-end.
- Remember to keep the latest `Enhanced Counter/main.py` uploaded to `7ab473762aeb446f` and `Powder Level/main.py` uploaded to `e665983523643436`.
- Both Walmart `onn` webcams have intermittent `VIDIOC_STREAMON` flakiness (mitigated by 3-try auto-retry; plan to replace with proper `UVC` + `MJPEG` borescope/microscope cameras).

## 3. Next Steps
1. **Expose test vs. operational timings in GUI Settings:** Add configurable `BIND_MS`, `PRIMER_LOW_MS`, `PRIMER_EMPTY_MS`, `LOW_MS`, `EMPTY_MS`, `RED_ALARM_MS`, and `VIB_PULSE_MS` with suggested bench-test vs. operational defaults (so users never need to edit Python to switch from testing to live press use!).
2. **Solo Powder Level calibration wizard (with future OLED + joystick):** Guided on-device setup: max container depth (auto `+10 cm` margin) → empty level → full level, saved to `powder_settings.json`, plus optional GUI Silence button.
3. **Hardware upgrades:** Replace flaky `onn` cams with proper `UVC` + `MJPEG` borescopes/microscopes; evaluate `VL6180X`/`VL53L0X` ToF laser sensor for Powder Level; consider wider multi-beam drop sensor ("light curtain") for the chute; 5-way digital joystick for Motor Controller; screw-terminal breakout boards.
4. **Optimization pass:** Measure Pico RAM (`gc.mem_free()`), flash (`os.statvfs("/")`), and loop timing (`ticks_us()`), trim temporary `print()` statements.
5. **Optional doc sync:** Copy generic **Section 9 (NiceGUI Basics Cheat-Sheet)** from `LEARNING_NOTES.md` into `Gipsy_Lab/LEARNING_NOTES.md`.
