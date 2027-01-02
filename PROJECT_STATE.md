# Project State — Reloading-Press-Monitor

*Last updated: 2027-01-02*

## 1. Completed
- **3-App Shared WAL-Mode SQLite Architecture Integrated into `Reloading-Press-Monitor`:**
  - **Normalized 3-table schema (`modules/db_config.py`, `modules/db_store.py`):** `reloading_log` → `range_sessions` (1-to-many trips) → `shots` (1-to-many FPS readings) + `combined_log_view` + `chrono_capture_queue`. Live ballistic calculations (`AVG`, `SD`, `ES`, `Min`, `Max`, `FT-LBS`, `PF`) compute dynamically from `shots` + `bullet_weight`.
  - **Public-safe Sample Database & Git Hygiene:** Built `data/sample_reloading.db` (60 published reference loads across 6 cartridges: 9mm Luger, 12 Gauge, 6.5 Grendel, .30-30 Win, .270 Win, .357 Mag + 18 sample 5-shot range sessions = 90 shots) and generated 13 KB `data/group_photos/sample_group_target.png`. Added `ensure_database()` first-run auto-seeding to `data/reloading.db` and updated `.gitignore` so personal `data/reloading.db`, WAL/SHM sidecars, and personal `data/group_photos/*` never enter Git.
  - **Archived NiceGUI V1:** Moved pre-upgrade CSV-backed `main.py`, `csv_editor.py`, `inventory_form.py`, plus clean sample CSVs into `Archived_GUIs/NiceGUI_V1/` and removed the obsolete working CSV files/modules.
  - **Press Monitor (`main.py`, `:8081`):** Migrated tabs/form from CSV to shared SQLite (`entry_form.py` + `log_grid.py`), mounted `/group_photos`, wired live Pico counts into `rounds_loaded`, and added searchable/typeable **`ID / Group` Pet Load prefill** (Favorites only, filtered by `Cartridge`, preserving live `rounds_loaded` count). Fixed synchronous `ui.clipboard.write()` in NiceGUI 4.2.
  - **Database Buddy (`database_buddy.py`, `:8082`):** Added standalone zero-hardware-dependency SQLite manager with **Bench Log**, multi-trip **Range Notes** (`Range Trip` selector + `+ New Trip` + Delete Trip + photo upload + adaptive shot logger), **View All** (full-column grid + enlarged, centered multi-trip audit Trip Cards for visual review & oopsie deletion), **Pet Loads**, Reports, and Joplin `.md` export.
  - **Range Buddy (`range_buddy.py`, `:8083`):** Added field shot-test cockpit with tactile rounded-square Gimbal D-pad, centered image-fitted **Live Feed** & **Captured Image** cards (matching `main.py`), single-line Shot Record Entry bar + adaptive shots table, multi-trip session bar, Cartridge rail, and durable SQLite **Chrono Capture Buffer**.
  - **Unified Project Nocturne Theme (`modules/theme.py`):** Consolidated all `app.colors(...)` keys (including `report_*` heading colors removed from `report_dialog.py` to prevent NiceGUI 4.2 overwrite clobbering), added `BRIGHT_RUBY = "#D94A64"` high-contrast accents, stripped leftover sky-blue/cyan tokens, and injected AG Grid row-selection/checkbox + focused dark-input CSS overrides.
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
1. **Multi-trip Load Reports & Joplin Markdown Export (`modules/report_dialog.py`, `modules/markdown_export.py`):** Update the View Report dialog and `.md` export to display **all** `range_sessions` (stacked trip cards / sections with per-trip shots, stats, notes, and photos) instead of only the active/latest trip.
2. **Bench interlock simulation (ready with parts on hand):** Wire two **`SSR-41FDD`** DC-to-DC solid-state relays in series on a low-voltage DC test rail (`K1` Safety Permissive + `K2` Start/Run + tactile E-stop sim → green test LED) before buying final mechanical safety relays / `22 mm` `1 NC + 1 NO` E-stop.
3. **Breadboard → Protoboard & harness upgrade:** Breadboard-layout solderable protoboards, `2.54 mm` female headers (socket Picos), `JST-XH` connector kit + crimper, `5V → 3.3V` external regulator (`3.3V_EXT` rail separate from Pico `3V3(OUT)`).
4. **Hardware upgrades:** `2–3×` `5 mm` IR break-beam chute curtain, `UVC` + `MJPEG` borescopes/microscopes, solo Powder Level calibration wizard (incoming OLED + joysticks), optional `VL6180X`/`VL53L0X` ToF sensor.
5. **3D-printed enclosures & mounts:** Snap-on ramp cover / break-beam chute, Pico protoboard cases, camera mounts, Pi 4 hub cradle (once 3D printer is back online).
6. **Code clarity & schema review pass:** Adopt the `"""docstring"""` + descriptive naming schema (with inline range/meaning comments like `# 0–65535 (0 = off, 65535 = max)`) across all `.py` files, reviewing cryptic shortcuts (e.g., `bullet_pct` → `bullet_feeder_speed_pct`).
7. **NEMA 34 automation — software-first + 80/20 FreeCAD mockup:** Keep local planning in gitignored `Ideas/Press_Automation_Methods.md`. Prototype step/dir + encoder/`ALM` + limits + E-stop state machine safely on the bench before buying heavy hardware; mock up 80/20 extrusion frame, mounting plates, linkage arc, and guarding in FreeCAD on desktop first. (Sibling ref repo: `~/Projects/AutoLee` for dry Lee APP press.)
8. **Future Suite Expansion — Headless 3-Mode Pi & "Range Buddy" hardware hooks (parking lot / long-term):**
   - **OLED/LCD + buttons mode switcher on Pi:** Select headless mode without a monitor — **Press Monitor** (`:8081`), **Database Buddy** (`:8082`), **Range Buddy** (`:8083`).
   - **200-yd target camera (`Pi Zero 2 W`):** 2-axis gimbal + manual zoom camera; offline directional Wi-Fi P2P bridge (e.g., TP-Link CPE210 / Ubiquiti Loco) for rock-solid 200+ yd line-of-sight range.
   - **Chronograph ingest → `chrono_capture_queue` / `shots`:** Caldwell audio-jack serial/TRRS adapter or BLE capture via Python `bleak`.
9. **Optimization pass:** Measure Pico RAM (`gc.mem_free()`), flash (`os.statvfs("/")`), and loop timing (`ticks_us()`).
10. **Optional doc sync:** Copy generic NiceGUI / Python notes from `LEARNING_NOTES.md` into `Gipsy_Lab/LEARNING_NOTES.md` (strictly sanitized).
