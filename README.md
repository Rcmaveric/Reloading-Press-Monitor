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
  - Dual live USB cameras (`MJPG` @ `30 fps` capture / `20 fps` browser preview, per-port `/dev/v4l/by-path` discovery so identical webcams stay separate).
  - Live Counter synced over USB serial with shared reset.
  - Dual-channel Feeder Controller integration (speed sliders snapped to `5%`, `Auto` toggle, press-and-hold `Feed`, persistent flash settings).
  - Live vertical **Powder Level** gauge & **Low Powder** button (Green / Yellow / Red + Blue out-of-range fault).
  - 3-state **Low Cases** / **Low Bullets** / **Low Powder** indicators (Yellow auto-clears, Red latches until reset).
  - Form Logging with recipe auto-fill (`normalize_key()` handles header casing/underscore differences) and editable CSV spreadsheet tabs.
- **Planned:**
  - Enhanced Counter Pico (IR drop counter, LDR primer watchdog, limit switches, mid-stroke binding timer, Primer/Powder vibrators).
  - Syncing Pico settings (`powder_settings.json`, `feeder_settings.json`, thresholds, calibration) into the GUI Settings dialog.
  - GUI Silence button for the Powder Level alarm.

### Hardware Modules (`Micro_Controller_Files/`)
- **Counter (`Counter/`):** Counts and reports press cycles over USB serial with a 20×4 I2C LCD and shared reset button.
- **Motor Control (`Motor Control/`):** Dual-channel PWM motor controller for Case & Bullet feeders with manual Feed, Auto mode, persistent speeds (`feeder_settings.json`), two-stage LDR break-beam watchdog (Yellow auto-clears; Red shuts down Auto and latches until reset), LEDs, and optional muted active buzzer.
- **Powder Level (`Powder Level/`):** `HC-SR04` ultrasonic sensor (via logic level shifter), `HW-478` RGB LED (Green / Yellow / Red + Blue out-of-range fault), active buzzer with mute switch (`GP13`), `KY-004` reset button (`GP12`), persistent `powder_settings.json`, and USB serial sync. Yellow auto-clears with a double-beep; Red latches a steady alarm after a delay until reset.

## Project Structure

| Path | Description |
| :--- | :--- |
| `main.py` | Main NiceGUI web server & dashboard entry point (requires `nicegui`, `opencv-python`, `pyserial`). |
| `modules/` | Reusable GUI cards, CSV editor, settings store, camera tools, and USB serial bridge. |
| `assets/` | Optional logos (`logo*.png`) and placeholder camera images. |
| `data/` | `settings.json`, `Reloading_Log.csv`, and `Cartridge_Recipe.csv`. *(Note: HTTPS is required by browsers to copy to the clipboard from a remote device.)* |
| `Micro_Controller_Files/` | MicroPython firmware for each Pico (`Counter/`, `Motor Control/`, `Powder Level/`), `Wiring.md`, and `Pico_Pinout.jpeg`. Upload each folder's `.py` files (skip `description.md`) to its Pico and check wiring with a meter before running a REPL test. |
| `Working_Sensors_RPI/` | Earlier standalone Raspberry Pi sensor scripts kept as reference before migrating to Picos. |
| `Archived_GUIs/` | Historical evolution of the GUI (`guizero` → `Tkinter` → class-based `Tkinter` → `NiceGUI`). |
| `Ideas/` | Planning mockup (`GUI.png`), flow chart (`Idea_Flow_Chart.jpg`), and schematic (`RPI_circuit.cddx` / `RPI_circuit.png`). |
| `LEARNING_NOTES.md` | Plain-English reference notes on NiceGUI, MicroPython, Python quirks, and hardware gotchas. |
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
