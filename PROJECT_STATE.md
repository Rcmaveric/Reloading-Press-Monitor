# Project State — Reloading-Press-Monitor

*Last updated: 2026-12-28*

## 1. Completed
- **All 3 Pico Firmwares Standardized, Upgraded & Flashed Live:**
  - Consistent `# ====` section layout, top-of-file pin maps, validation helpers, atomic `.tmp` + `os.rename()` flash saves, and clean `finally:` shutdown across **all 3 boards**.
  - **Enhanced Counter — V2 (`Micro_Controller_Files/Enhanced Counter/main.py`, `7ab473762aeb446f`):**
    - Supersedes `Counter/` (V1 legacy).
    - 4 `use_*` toggles (Basic/Turret/IR+Vib/Progressive presets, conditional pin init) + 4 live configurable timings (`vib_pulse_ms`, `bind_s`, `primer_low_s`, `primer_empty_s`) in `counter_settings.json`.
    - Independent per-fault Master Caution Ack/Reset (`binding_acked`, `primer_acked`) with `[ACK]` LCD tags (`CAUTION:BINDING[ACK]` / `PRIMER EMPTY [ACK]`).
    - Smart `SET_CONFIG:` reboots **only** when `use_*` toggles change; timing edits apply live with zero reboot.
  - **Motor / Feeder Control (`Micro_Controller_Files/Motor Control/main.py`, `e665983523915d36`):**
    - Configurable 1-/2-channel mode (`use_case_feeder`, `use_bullet_feeder` presets for Progressive vs. single-hopper APP presses) + live `low_s`/`empty_s` in `feeder_settings.json`.
    - Independent per-channel Master Caution Ack/Reset (`case_acked`, `bullet_acked`): acking Case never silences Bullet Low/Empty (and vice versa).
    - Discrete 3-LED status per channel (`Case`: Green `GP15` / Yellow `GP19` / Red `GP18`; `Bullet`: Green `GP16` / Yellow `GP0` / Red `GP1`; `GP20` kept for Case motor PWM).
    - Boot hint reminds operators that default feeder speed is `0%` (must raise speed before testing Manual/Auto Feed). Updated `description.md` and `Wiring.md`.
  - **Powder Level (`Micro_Controller_Files/Powder Level/main.py`, `e665983523643436`):**
    - Added `red_alarm_s`, `config_valid()`, two-stage Master Caution Ack/Reset (`alarm_acked`), 2-color R/G status LED (`GP0`/`GP1`, `220 Ω` per leg; solid Green = alive & clear, blinking Red = unacked, solid Red = acked).
    - Suppressed Yellow double-beep while Red is latched/acked; cleaned duplicate reset lines.
    - Added `STATE_HEARTBEAT_MS = 2_000` so boot/reconnect never sticks at Blue (`fault`).
- **Full NiceGUI Dashboard Integration & Operational Test Passed:**
  - `modules/serial_bridge.py`: Added `0.1 s` RP2040 USB-CDC DTR settle delay before sending `GET_STATE\n` on connect.
  - `modules/settings_store.py` & `modules/settings_panel.py`: Wired all 3 Pico sections (toggles + timings + test vs. operational hints + strict ordering validation); updated defaults to **`Press Monitor: Computer`** and **`logo5_2.png`**.
  - `modules/image_panel.py`: Automatically hides Case or Bullet Feeder slider card when its channel toggle is disabled.
  - `main.py`: Added `*_acked` & `use_*_feeder` state keys; smart `push_hardware_settings()` sends `SET_CONFIG:` only to Picos whose settings actually changed.
  - Verified live on Raspberry Pi 4 (`crimson-hole`) with all 3 Picos + Teslong endoscope (`f007:a999`) + `onn` webcam (`3938:1300`): **`76.5%` CPU idle**, `1.6 GiB / 3.7 GiB` RAM (`0 B` swap), **`37.9 °C`**, **`throttled=0x0`**. First-boot Powder Level Blue-stick bug confirmed fixed.
- **Inventory, Power Architecture & Branding:**
  - Created `INVENTORY.md` (current stash incl. `SSR-41FDD`, `AJS1319 A03`, `SRA-05VDC-CL`, `XY-MOS`/`AOD4184`, kits; incoming orders; prioritized shopping list; AFCS-style **Uncoupled Mode** via Micro-USB + `3.3V_EXT` rail vs. **Coupled Mode** via powered USB hub — incl. Pi 4 PoE header warning).
  - Created `assets/logo_github.png` (`720×720`, `883.4 KB` for GitHub `< 1 MB` limit); trimmed `logo3.png` / `logo5.png`; added `4:1` banner `logo5_2.png` (`2048×512`) and locked `dashboard.py` logo card height (`max-h-44`) for consistent Android tablet zoom.

## 2. Current Notes
- Removed `assets/logo2.png` from GitHub hosting (kept backed up locally in Pi Pictures folder).
- Reminder: `Motor Control` fresh defaults start at `0%` speed — bump speed above `0%` after deleting/recreating `feeder_settings.json`.
- Both `onn` webcams remain on the replacement list (`UVC` + `MJPEG` borescopes/microscopes), though swapping the flakier unit onto the hub with the Teslong endoscope connected cleanly on first try.

## 3. Next Steps
1. **Bench interlock simulation (ready with parts on hand):** Wire two **`SSR-41FDD`** DC-to-DC solid-state relays in series on a low-voltage DC test rail (`K1` Safety Permissive + `K2` Start/Run + tactile E-stop sim → green test LED) before buying final mechanical safety relays / `22 mm` `1 NC + 1 NO` E-stop.
2. **Breadboard → Protoboard & harness upgrade:** Breadboard-layout solderable protoboards, `2.54 mm` female headers (socket Picos), `JST-XH` connector kit + crimper, `5V → 3.3V` external regulator (`3.3V_EXT` rail separate from Pico `3V3(OUT)`).
3. **Hardware upgrades:** `2–3×` `5 mm` IR break-beam chute curtain, `UVC` + `MJPEG` borescopes/microscopes, solo Powder Level calibration wizard (incoming OLED + joysticks), optional `VL6180X`/`VL53L0X` ToF sensor.
4. **3D-printed enclosures & mounts:** Snap-on ramp cover / break-beam chute, Pico protoboard cases, camera mounts, Pi 4 hub cradle (once 3D printer is back online).
5. **Optimization pass:** Measure Pico RAM (`gc.mem_free()`), flash (`os.statvfs("/")`), and loop timing (`ticks_us()`).
6. **Optional doc sync:** Copy generic NiceGUI / Python notes from `LEARNING_NOTES.md` into `Gipsy_Lab/LEARNING_NOTES.md` (strictly sanitized).
