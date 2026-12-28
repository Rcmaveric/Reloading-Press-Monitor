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
A modular **web GUI** hosted on a Raspberry Pi (or similar SBC / repurposed computer) that pairs with USB cameras and standalone **Raspberry Pi Pico** modules to monitor a progressive reloading press.

Each hardware module is designed to work **standalone offline** or linked over USB serial to the web dashboard, accessible from any tablet, phone, laptop, or monitor over local Wi-Fi or USB tethering.

## Why Build This?
I own several Lee reloading presses — primarily a Lee Progressive Press — and they can be finicky. Commercial monitoring/automation kits are expensive, proprietary, and usually built for Dillon presses. This project replicates and expands that functionality in an open, modular, affordable setup focused on safety, reliability, and quality of life.

## Current Progress

### Main GUI (`main.py`)
- **Working:**
  - Dual live USB cameras (`MJPG` @ `30 fps` capture / `20 fps` browser preview, per-port `/dev/v4l/by-path` discovery, 3-attempt auto-retry on connect).
  - **Enhanced Counter V2** live sync over USB serial (`count`, `Low Primers`, `Binding`, shared reset, dynamic **Buzz Primer** / **Buzz Powder** buttons that hide when vibrators are disabled).
  - Configurable 1-/2-channel **Feeder Motor Controller** integration (`Progressive` dual-channel vs. single-hopper `APP` press modes; unused feeder card hides automatically; speed sliders snapped to `5%`, `Auto` toggle, press-and-hold `Feed`, persistent flash settings).
  - Live vertical **Powder Level** gauge & **Low Powder** button (Green / Yellow / Red + Blue out-of-range fault; `2 s` heartbeat + `0.1 s` DTR settle fix eliminate stuck-Blue boot reads).
  - **All 5 warning indicators live** (`Low Cases`, `Low Powder`, `Low Primers`, `Low Bullets`, `Binding`) with independent two-stage Master Caution Acknowledge → Reset on all 3 Picos.
  - **Settings dialog (`File → Settings`):** Configures all 3 Picos — **Counter V2** toggles & timings (`counter_settings.json`), **Feeder** channel toggles & timings (`feeder_settings.json`), and **Powder Level** calibration/zones/alarm delay (`powder_settings.json`). Feature/channel toggles auto-reboot only the affected Pico; timing & calibration changes apply live with zero reboot. Default title: **`Press Monitor: Computer`**, default banner: **`logo5_2.png`**.
  - Form Logging with recipe auto-fill (`normalize_key()` handles header casing/underscore differences) and editable CSV spreadsheet tabs.
- **Planned:**
  - Dual-relay safety interlock & `22 mm` `1 NC + 1 NO` hardwired E-stop (bench sim ready using `SSR-41FDD` DC-to-DC SSRs).
  - Solo LCD/OLED calibration wizard for Powder Level (max container depth → empty → full).
  - `5 mm` IR break-beam chute curtain (`2–3×` pairs) and `UVC` + `MJPEG` borescope/microscope cameras.

### Hardware Modules (`Micro_Controller_Files/`)
- **Counter — V1 (`Counter/`, legacy):** Original basic microswitch + 20×4 I2C LCD counter kept for reference/fallback (no longer actively developed).
- **Enhanced Counter — V2 (`Enhanced Counter/`, current / main):** Single configurable Pico firmware driven by `counter_settings.json` (presets: **Basic**, **Turret**, **IR + Vibrators**, **Enhanced/Progressive**). Only initializes enabled pins! Includes `KY-032` 38 kHz IR drop IRQ or manual `GP8` button, Primer LDR watchdog, Extend/Retract limit switches with retract vibrator pulse & mid-stroke Binding timer, manual/remote Buzz buttons, configurable `vib_pulse_ms`/`bind_s`/`primer_low_s`/`primer_empty_s` (live, no reboot), independent per-fault Master Caution Ack/Reset with `[ACK]` LCD tags, buzzer/mute, and smart `SET_CONFIG:` over USB serial.
- **Motor Control (`Motor Control/`):** Configurable 1- or 2-channel PWM motor controller for **Case** & **Bullet** feeders (`use_case_feeder`/`use_bullet_feeder` presets for Progressive vs. single-hopper APP presses), per-channel discrete status LEDs (`Case`: `GP15/19/18`, `Bullet`: `GP16/0/1`), manual Feed, Auto mode, persistent speeds (`feeder_settings.json`, default **`0%`** — raise speed before testing!), configurable `low_s`/`empty_s`, independent per-channel Master Caution Ack/Reset, and smart `SET_CONFIG:` / `REBOOT` over USB serial.
- **Powder Level (`Powder Level/`):** `HC-SR04` ultrasonic sensor (via logic level shifter), `HW-478` RGB LED (Green / Yellow / Red + Blue out-of-range fault), 2-color Red/Green latch status LED (`GP0`/`GP1`, `220 Ω` per leg; solid Green = alive & clear, blinking Red = unacked, solid Red = acked), active buzzer with mute switch (`GP13`), `KY-004` reset button (`GP12`), persistent `powder_settings.json` (`empty_cm`, `full_cm`, `max_valid_cm`, `yellow_pct`, `red_pct`, `red_alarm_s`), Yellow beep suppression while latched, `2 s` `STATE:` heartbeat, live `SET_CONFIG:` / `REBOOT` over USB serial, and sync to the GUI's Powder Level gauge & Low Powder button.

## Project Structure

| Path | Description |
| :--- | :--- |
| `main.py` | Main NiceGUI web server & dashboard entry point (requires `nicegui`, `opencv-python`, `pyserial`). |
| `modules/` | Reusable GUI cards, CSV editor, settings store, camera tools, and USB serial bridge. |
| `assets/` | Optional logos (`logo*.png`) and placeholder camera images. |
| `data/` | `settings.json`, `Reloading_Log.csv`, and `Cartridge_Recipe.csv`. *(Note: HTTPS is required by browsers to copy to the clipboard from a remote device.)* |
| `Micro_Controller_Files/` | MicroPython firmware for each Pico (`Counter/` V1 legacy, `Enhanced Counter/` V2 main, `Motor Control/`, `Powder Level/`), `Wiring.md`, and `Pico_Pinout.jpeg`. Upload each folder's `.py` files (skip `description.md`) to its Pico and check wiring with a meter before running a REPL test. |
| `Working_Sensors_RPI/` | Earlier standalone Raspberry Pi sensor scripts kept as reference before migrating to Picos. |
| `Archived_GUIs/` | Historical evolution of the GUI (`guizero` → `Tkinter` → class-based `Tkinter` → `NiceGUI`). |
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
