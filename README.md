# Reloading Press Monitor

> **⚠️ SAFETY WARNING & DISCLAIMER**
>
> Ammunition reloading is an **inherently dangerous process**. Improper charges (double charges, squibs, wrong powder), damaged components, or mechanical failures can cause catastrophic firearm damage, severe injury, or death.
>
> - **Operator assistance only:** Every script, sensor, alarm, and future automation feature in this repository is meant to **assist** an attentive human operator — **never** to replace active, eyes-on supervision. Do not leave a press unattended while operating, even with sensors or alarms enabled.
> - **Never rely solely on DIY electronics:** Sensors, microcontrollers, software, and wireless links can fail, drift, or miss a fault. Always verify powder charges, primer seating, case condition, and published load data directly using established safe reloading practices.
> - **No warranty / use at your own risk:** This project is provided **"AS IS"**, without warranty of any kind, express or implied. By building, modifying, or using any hardware or code from this repository, you accept full responsibility for safe operation and any resulting damage or injury.

---

## Overview
A modular **web GUI suite** built with **NiceGUI** and **SQLite (WAL mode)**, hosted on a Raspberry Pi (or any Linux/Windows/macOS computer). It pairs USB cameras and standalone **Raspberry Pi Pico** modules with a shared 3-app reloading & range database:

- **Press Monitor (`main.py`, `:8081`):** Live bench cockpit with 3 Pico bridges, dual USB cameras, alarms/vibrators, New Entry form with **Pet Load (`ID / Group`) recipe prefill** + live Pico round-count feed, synced **Pet Loads (Favorites)** & **Reloading Log** tabs, and on-demand Load Report popups.
- **Database Buddy (`database_buddy.py`, `:8082`):** Pure SQLite data & analysis manager with **zero hardware/camera dependencies** — runs anywhere (Pi, laptop, desktop). Includes **Bench Log**, multi-trip **Range Notes** (with target photo upload & shot logging), **View All** (full-column grid + multi-trip visual audit Trip Cards), **Pet Loads**, Load Reports, and Joplin `.md` export.
- **Range Buddy (`range_buddy.py`, `:8083`):** Field shot-test cockpit with Gimbal D-pad & Live/Captured image cards, environment strip, single-line shot entry bar + adaptive shots table, multi-trip session selector, Cartridge rail, and a durable **Chrono Capture Buffer** staging queue.

Each hardware module still works **standalone offline** or linked over USB serial to the web dashboard, accessible from any tablet, phone, laptop, or monitor over local Wi-Fi or USB tethering.

## Why Build This?
I own several Lee reloading presses — primarily a Lee Progressive Press — and they can be finicky. Commercial monitoring/automation kits are expensive, proprietary, and usually built for Dillon presses. This project replicates and expands that functionality in an open, modular, affordable setup focused on safety, reliability, and quality of life.

## Quick Start
```bash
# Install dependencies (for full Press Monitor with cameras + Picos):
pip install nicegui opencv-python pyserial

# Launch any (or all three concurrently over WAL-mode SQLite):
python main.py             # Press Monitor   -> http://localhost:8081
python database_buddy.py   # Database Buddy  -> http://localhost:8082
python range_buddy.py      # Range Buddy     -> http://localhost:8083
```

> **First-run Sample Database:** On first launch, if `data/reloading.db` does not exist yet, the suite automatically copies `data/sample_reloading.db` (60 published reference loads across 6 cartridges + 18 sample 5-shot range sessions + placeholder target photo `data/group_photos/sample_group_target.png`) to `data/reloading.db`. Your live `data/reloading.db` and personal photos under `data/group_photos/` are **gitignored** so personal load data never leaks into commits. Always verify published load data against current manufacturer manuals, QuickLOAD, or Gordon's Reloading Tool before loading.

## Current Progress

### 3-App NiceGUI & Shared SQLite Suite
- **Working:**
  - **Shared WAL-mode 3-table SQLite schema (`modules/db_config.py`, `modules/db_store.py`):** Normalized `reloading_log` → `range_sessions` (1-to-many trips) → `shots` (1-to-many FPS readings) + `combined_log_view` + `chrono_capture_queue`. Velocity and ballistic stats (`AVG`, `SD`, `ES`, `Min`, `Max`, `FT-LBS`, `PF`) compute live from raw `shots` + `bullet_weight` so derived values never drift out of sync.
  - **Unified Project Nocturne Dark Theme (`modules/theme.py`):** Centralized `app.colors(...)` palette (`#171719` / `#242428` / `#650014` crimson + `#D94A64` high-contrast ruby accent) with AG Grid row-selection/checkbox and dark-input CSS overrides shared across all 3 apps.
  - **Press Monitor (`main.py`, `:8081`):**
    - Dual live USB cameras (`MJPG` @ `30 fps` capture / `20 fps` browser preview, per-port `/dev/v4l/by-path` discovery, 3-attempt auto-retry on connect).
    - **Enhanced Counter V2** live sync over USB serial (`count`, `Low Primers`, `Binding`, shared reset, dynamic **Buzz Primer** / **Buzz Powder** buttons).
    - Configurable 1-/2-channel **Feeder Motor Controller** integration (`Progressive` dual-channel vs. single-hopper `APP` press modes; unused feeder card hides automatically; `5%` snapped sliders, `Auto` toggle, press-and-hold `Feed`, persistent flash settings).
    - Live vertical **Powder Level** gauge & **Low Powder** button (Green / Yellow / Red + Blue out-of-range fault; `2 s` heartbeat + `0.1 s` DTR settle fix).
    - **All 5 warning indicators live** (`Low Cases`, `Low Powder`, `Low Primers`, `Low Bullets`, `Binding`) with independent two-stage Master Caution Acknowledge → Reset on all 3 Picos.
    - **Settings dialog (`File → Settings`):** Configures all 3 Picos live (`counter_settings.json`, `feeder_settings.json`, `powder_settings.json`); toggles auto-reboot only the affected Pico while timings & calibration apply live with zero reboot.
    - Centered **New Entry** form (`modules/entry_form.py`) with `Cartridge` filter + searchable/typeable **`ID / Group`** Pet Load prefill (Favorites only, preserving live Pico `rounds_loaded` count), synced **Pet Loads (Favorites)** & **Reloading Log** AgGrid tabs, and **View Report** popup.
  - **Database Buddy (`database_buddy.py`, `:8082`):**
    - **Bench Log** + New Entry form, **Range Notes** (multi-trip `Range Trip` dropdown, `+ New Trip`, Delete Trip, target photo uploader, adaptive shot logger), **View All** (full-column grid with column picker + centered multi-trip audit Trip Cards for visual review & oopsie cleanup), **Pet Loads (Favorites)**, Load Reports, and Joplin `.md` export.
  - **Range Buddy (`range_buddy.py`, `:8083`):**
    - Full-screen field cockpit with tactile Gimbal D-pad, image-fitted **Live Feed** & **Captured Image** cards, manual environment strip (ready for BME280), single-line Shot Record Entry bar + adaptive shots table, multi-trip session bar, Cartridge rail, and durable SQLite **Chrono Capture Buffer**.
- **Planned:**
  - Multi-trip Load Report & Joplin `.md` export (`modules/report_dialog.py` & `modules/markdown_export.py` rendering every range trip card for a load).
  - Dual-relay safety interlock & `22 mm` `1 NC + 1 NO` hardwired E-stop (bench sim ready using `SSR-41FDD` DC-to-DC SSRs).
  - Solo LCD/OLED calibration wizard for Powder Level (max container depth → empty → full).
  - `5 mm` IR break-beam chute curtain (`2–3×` pairs) and `UVC` + `MJPEG` borescope/microscope cameras.
  - Live Pi Zero 2 W target camera + gimbal servos and chronograph ingest (`bleak` BLE / audio-jack TRRS) for Range Buddy.

### Hardware Modules (`Micro_Controller_Files/`)
- **Counter — V1 (`Counter/`, legacy):** Original basic microswitch + 20×4 I2C LCD counter kept for reference/fallback (no longer actively developed).
- **Enhanced Counter — V2 (`Enhanced Counter/`, current / main):** Single configurable Pico firmware driven by `counter_settings.json` (presets: **Basic**, **Turret**, **IR + Vibrators**, **Enhanced/Progressive**). Only initializes enabled pins! Includes `KY-032` 38 kHz IR drop IRQ or manual `GP8` button, Primer LDR watchdog, Extend/Retract limit switches with retract vibrator pulse & mid-stroke Binding timer, manual/remote Buzz buttons, configurable `vib_pulse_ms`/`bind_s`/`primer_low_s`/`primer_empty_s` (live, no reboot), independent per-fault Master Caution Ack/Reset with `[ACK]` LCD tags, buzzer/mute, and smart `SET_CONFIG:` over USB serial.
- **Motor Control (`Motor Control/`):** Configurable 1- or 2-channel PWM motor controller for **Case** & **Bullet** feeders (`use_case_feeder`/`use_bullet_feeder` presets for Progressive vs. single-hopper APP presses), per-channel discrete status LEDs (`Case`: `GP15/19/18`, `Bullet`: `GP16/0/1`), manual Feed, Auto mode, persistent speeds (`feeder_settings.json`, default **`0%`** — raise speed before testing!), configurable `low_s`/`empty_s`, independent per-channel Master Caution Ack/Reset, and smart `SET_CONFIG:` / `REBOOT` over USB serial.
- **Powder Level (`Powder Level/`):** `HC-SR04` ultrasonic sensor (via logic level shifter), `HW-478` RGB LED (Green / Yellow / Red + Blue out-of-range fault), 2-color Red/Green latch status LED (`GP0`/`GP1`, `220 Ω` per leg; solid Green = alive & clear, blinking Red = unacked, solid Red = acked), active buzzer with mute switch (`GP13`), `KY-004` reset button (`GP12`), persistent `powder_settings.json` (`empty_cm`, `full_cm`, `max_valid_cm`, `yellow_pct`, `red_pct`, `red_alarm_s`), Yellow beep suppression while latched, `2 s` `STATE:` heartbeat, live `SET_CONFIG:` / `REBOOT` over USB serial, and sync to the GUI's Powder Level gauge & Low Powder button.

## Project Structure

| Path | Description |
| :--- | :--- |
| `main.py` | **Press Monitor** NiceGUI server (`:8081` — Picos, cameras, dashboard, SQLite Bench Log & Pet Loads). |
| `database_buddy.py` | **Database Buddy** standalone SQLite manager (`:8082` — zero hardware deps; Bench, multi-trip Range Notes, View All audit cards, Reports & Joplin export). |
| `range_buddy.py` | **Range Buddy** field shot-test cockpit (`:8083` — Gimbal/camera stubs, multi-trip logger, Chrono Capture Buffer). |
| `modules/` | Shared SQLite storage (`db_config.py`, `db_store.py`), UI views (`entry_form.py`, `log_grid.py`, `range_entry_panel.py`, `shots_panel.py`, `report_dialog.py`, `markdown_export.py`), unified Project Nocturne theme (`theme.py`), hardware cards (`dashboard.py`, `image_panel.py`, `camera_*.py`, `slider_card.py`, `widgets.py`), settings store/panel, and USB serial bridge. |
| `assets/` | Optional logos (`logo*.png`) and placeholder camera images. |
| `data/` | `settings.json`, tracked `sample_reloading.db` + `group_photos/sample_group_target.png`, and gitignored working `reloading.db` + personal `group_photos/`. *(Note: HTTPS is required by browsers to copy to the clipboard from a remote device.)* |
| `Micro_Controller_Files/` | MicroPython firmware for each Pico (`Counter/` V1 legacy, `Enhanced Counter/` V2 main, `Motor Control/`, `Powder Level/`), `Wiring.md`, and `Pico_Pinout.jpeg`. Upload each folder's `.py` files (skip `description.md`) to its Pico and check wiring with a meter before running a REPL test. |
| `Working_Sensors_RPI/` | Earlier standalone Raspberry Pi sensor scripts kept as reference before migrating to Picos. |
| `Archived_GUIs/` | Historical evolution of the GUI (`1_GUIZero/` → `2_Tkinter/` → `3_Tkinter_Classes/` → `NiceGUI_V1/` CSV-backed release). |
| `Ideas/` | Planning mockup (`GUI.png`), flow chart (`Idea_Flow_Chart.jpg`), and schematic (`RPI_circuit.cddx` / `RPI_circuit.png`). |
| `LEARNING_NOTES.md` | Plain-English reference notes on NiceGUI, MicroPython, Python quirks, and hardware gotchas. |
| `INVENTORY.md` | Current bench inventory, incoming orders, prioritized shopping list, and AFCS-style Uncoupled/Coupled power architecture notes. |
| `PROJECT_STATE.md` | Running handoff log of completed work, active notes, and next steps. |

## Credits & Useful Links
- **Lee Low Primer Warning sensor housing** (by **KPK3iF**): https://www.thingiverse.com/thing:4303576
- **Primer bore-cam mount** (by **RHaggmark**): https://www.thingiverse.com/thing:3980090
- **Case feeder press mount** (TinkerCad): https://www.tinkercad.com/things/eshs1PygjrH
- **Open-source monitor models** (TinkerCad): https://www.tinkercad.com/things/efoQFT3AIY3 and https://www.tinkercad.com/things/7L2IhnNIFGC
- **Case feeder** (remixed case dropper): https://www.thingiverse.com/thing:3607034
- **Bullet feeder:** Originally based on AmmoMike's OBF *(removed from Thingiverse)*.
- **Powder Hopper Level Gauge & Alarm inspiration** (by **Nathan Darnell**): https://github.com/nathandarnell/Reloading-Powder-Hopper-Level-Gauge-and-Alarm *(our MicroPython Pico firmware was written from scratch, inspired by his concept).*

*Huge thanks to everyone who designs and shares 3D-printable hardware and open-source code.*
