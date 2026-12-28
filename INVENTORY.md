# Hardware Inventory, Power Modes & Shopping List

*Last updated: 2026-12-27*

A running catalog of what is already on the bench, what is on the way, what to buy next, and how **Uncoupled** vs. **Coupled** power architectures work for the Reloading Press Monitor.

---

## 1. Operating Modes (AFCS-Style Architecture)

### Uncoupled Mode (Standalone / Solo Pico)
Each Pico module runs on its own without the Raspberry Pi dashboard.
- **Power input:** Any clean `5 VDC` wall wart or powered USB hub → `USB-A` to `Micro-USB` cable.
- **Protoboard dual-rail plan:**
  - **`5V` rail:** Taken from Pico `VBUS` (for `5V` modules like `HC-SR04`, `20×4` LCD backlight, etc.). Use logic-level shifters for any `5V` signal returning to a `3.3V` Pico GPIO.
  - **`3.3V_EXT` rail:** External `5V → 3.3V` regulator fed from `VBUS` to offload external sensors, OLEDs, LEDs, and IR modules so the Pico's onboard regulator doesn't brown out.
  - **Key rule:** Keep **`3.3V_EXT` separate from the Pico's `3V3(OUT)` pin** — never tie two `3.3V` regulators directly together (they will fight each other). Share **GND** across everything!
  - **Input choice:** Use the Pico's built-in **Micro-USB port** (skip `VSYS` backfeeding — keeps it simple and avoids extra power jacks).

### Coupled Mode (Pi 4 + All Picos + Cameras)
Full dashboard mode with all 3 Picos and USB cameras feeding `crimson-hole` (Raspberry Pi 4).
- **Important Pi 4 PoE Header Warning:** Do **NOT** apply `5 VDC` to the Pi 4's 4-pin PoE header! Those pins connect directly to the Ethernet magjack center taps (designed for raw `37–57 VDC` PoE input). Feeding `5V` there will not power the Pi and can damage the Ethernet hardware.
- **Important GPIO/USB note:** The Pi 4's 40-pin GPIO header cannot act as a USB 2.0 host bus, so a hub still connects to one of the Pi's external USB ports.
- **Clean "Powered USB Hub Backpack" Options (top stays open for cooling & GPIOs):**
  1. **Recommended (safest):** Mount a bare/slim `5V 4–5A` powered USB hub on standoffs **underneath** the Pi 4 (3D-printed sandwich cradle). Connect data with a short **U-bridge / flat `USB-A` jumper** and feed Pi power via a short **`USB-C` pigtail** (keeps the Pi 4's onboard USB-C protection circuitry active!).
  2. **Clean solder-free header power:** Feed a regulated **`5.1V` (3–5 A)** rail with an **inline fuse / polyfuse** directly to the underside of 40-pin header **`5V` (pins `2`/`4`) and `GND` (pin `6`)** — leaves the top header completely clear for heatsinks, fans, or future GPIO wiring.
  3. **Standard hub fallback:** Keep using a dedicated powered USB hub with its own power brick for the Picos/cameras alongside the Pi 4's own `5.1V` supply.

---

## 2. Current Bench Inventory (On Hand)

### Compute, Microcontrollers & Peripherals
| Item | Qty | Notes / IDs |
| :--- | :---: | :--- |
| Raspberry Pi 4 (`crimson-hole`, `aarch64`) | 1 | Main dashboard host |
| Raspberry Pi Pico — **Counter V2** | 1 | USB serial: `7ab473762aeb446f` |
| Raspberry Pi Pico — **Motor / Feeder Control** | 1 | USB serial: `e665983523915d36` |
| Raspberry Pi Pico — **Powder Level** | 1 | USB serial: `e665983523643436` |
| Powered USB hubs | 2 | One rated `2500 mA`; both power Picos cleanly |
| `onn` USB webcams (`3938:1300`, `SN0001`) | 2 | Working w/ `MJPG` + `by-path` + retry (flaky firmware) |
| Legacy USB microscope camera (~$20) | 1 | Connects cleanly every time (good benchmark ref) |
| Full & half solderless breadboards + Duponts | Multiple | Heavy usage — ready to transition to protoboards |

### Component Kits & Discrete Parts
| Item | Qty | Notes |
| :--- | :---: | :--- |
| Keyestudio **37-in-1** sensor kit | 1 | Includes `KY-032`, `KY-004`, `HW-478`, `KY-008`, etc. |
| Molence **5162-piece** DIY electronics kit | 1 | Resistors, caps, LEDs, transistors, buttons, etc. |
| Photoresistors (LDR) pack | ~50 | Currently used for Primer/Feeder optical watchdogs |
| Zener diode assortment kit | 1 | Various breakdown voltages |
| `1N4148` switching diodes | Pack | Fast small-signal diodes (OK for light bench tests) |

### Relays, SSRs & Power Switching Modules
| Item | Qty | Specs & Notes |
| :--- | :---: | :--- |
| **`SSR-41FDD`** solid-state relay | ~12 | **DC-to-DC ONLY!** In: `3–32 VDC` (built-in LED, polarity matters). Out: `5–60 VDC`, `1.5 A` cont. / `6 A` peak. **No AC!** Great for K1/K2 bench interlock sim. |
| **`AJS1319 A03`** (`JS1-5V-F`) mechanical relay | 2 | SPDT (1 Form C), Coil: `5 VDC` / `~72 mA` (`69.4 Ω`). Contacts: `10 A @ 250 VAC` / `5 A @ 30 VDC` N.O. Needs driver + flyback diode. |
| **`SRA-05VDC-CL`** mechanical relay | 2 | SPDT (1 Form C), Coil: `5 VDC` / `~120 mA` (`42 Ω`). Needs driver + flyback diode. |
| **`XY-MOS`** MOSFET switch module | Multi* | Verify `PC817` optocoupler chip for direct `3.3V` trigger |
| **`AOD4184`** isolation MOSFET module | Multi* | Low-side N-MOSFET switch (`5–36 VDC`), great for motors/vibrators/coils |

*\*Update exact quantities when you count the drawer.*

### Active Press Monitor Sensors & Indicators
- `HC-SR04` ultrasonic distance sensor + logic-level shifter (`Powder Level`)
- `HW-478` RGB LED module (external resistors added — clone had no SMD resistors)
- 3-pin 2-color Red/Green LED module (`GP0`=Green, `GP1`=Red, `220 Ω` resistors — common cathode `-`)
- `KY-032` 4-pin modulated IR sensor (`38 kHz`, 2 pots — current bench drop counter)
- `LM393` IR proximity sensor module (backup / short range)
- `KY-004` tactile switch modules, mute toggles, active buzzers
- `20×4` I2C LCD (`Counter V2`)

---

## 3. On Order / Incoming

- [ ] Analog joysticks *(ordered)*
- [ ] Digital (5-way) joysticks *(ordered)*
- [ ] OLED displays *(ordered — for solo calibration wizard / compact readouts)*
- [ ] *(Add the "few other things" here once you check your order receipts!)*

---

## 4. Shopping List

### Priority 1 — Safety Interlock, Counting & Cameras
- [ ] **`22 mm` latching mushroom E-Stop switch (`1 NC + 1 NO` isolated contact blocks)** — `NC` cuts load power directly in hardware; `NO` signals the Pi (`E-STOP ENGAGED`).
- [ ] **`5 mm` IR break-beam sensor pairs (2–3×)** — Adafruit `#2168` / `#2167` style (`940 nm` emitter + receiver, `3.3V`), for snap-on chute extension drop curtain.
- [ ] **Proper `UVC` + `MJPEG` borescope / microscope cameras (2×)** — Replace flaky `onn` webcams.
- [ ] **`1N4001` / `1N4007` rectifier/flyback diodes** *(check Molence kit first)* — Beefier than `1N4148` for inductive relay coils & motors.
- [ ] **Force-guided / industrial mechanical relays or contactors** *(later, for real press automation — do NOT rely solely on SSRs for mains safety cutouts!)*

### Priority 2 — Breadboard → Protoboard & Harness Upgrade
- [ ] **Breadboard-layout double-sided solderable protoboards (`2.54 mm`)** — e.g., ElectroCookie or Elegoo (matches breadboard row/rail layout for drop-in migration).
- [ ] **`2.54 mm` female pin headers** — Socket every Pico like an avionics LRU (easy swap/unbrick!).
- [ ] **PCB screw terminal blocks (`2.54 mm` or `5.08 mm` pitch)** — Power rails, motors, and panel-mounted switches.
- [ ] **`JST-XH` (`2.54 mm`) connector kit** — Polarized, locking, vibration-resistant (handles `~3 A`; easier to crimp than `JST-PH`).
- [ ] **Ratcheting micro-crimper** — e.g., `SN-28B`, `IWS-2820M`, or `Engineer PA-09` (if not already owned).
- [ ] **Heat-shrink tubing assortment** — Strain relief & splice protection.
- [ ] **Wago 221 lever-nut assortment** — Fast, clean bench power distribution.
- [ ] **Bootlace ferrules + crimper** *(optional)* — Cleaner, vibration-safe ends for screw terminals.

### Priority 3 — Uncoupled & Coupled Power Hardware
- [ ] **`5V → 3.3V` regulators (`AMS1117-3.3` / `LD1117V33` or mini buck modules)** + filter caps — Dedicated `3.3V_EXT` rail for Uncoupled protoboards.
- [ ] **Bi-directional 4-ch `3.3V ↔ 5V` logic-level shifters** (spare pack).
- [ ] **`5.1V / 4–5A` powered USB hub** *(later: look for a bare-PCB form-factor hub with `USB-C` power pass-through)* — For rock-solid Coupled Mode with 2 cameras + 3 Picos (no voltage droop).
- [ ] **Short flat `USB-C` to `USB-C` & `USB-A` jumpers** — Clean Pi 4 hub/backpack wiring (keeps onboard USB-C protection active).

### Priority 4 — 3D Printing & Future Experiments
- [ ] **Brass heat-set threaded inserts (`M2`, `M2.5`, `M3`) + socket-head screw kit** — Clean serviceable enclosures, chute covers, and Pi backpack standoffs.
- [ ] **`VL6180X` or `VL53L0X` ToF laser distance sensor** — Upgrade test for Powder Level (tighter beam than `HC-SR04`, inspired by Nathan Darnell).
- [ ] **`INA219` / `INA260` I2C current & voltage sensor** — Experiment with detecting motor stalls, feeder jams, or `5V` rail brownouts in software.
- [ ] **Hall-effect magnetic switches (e.g., `A3144` / `SS49E`) + small neodymium magnets** — Non-contact, dust-proof replacement experiments for mechanical limit switches!
- [ ] **`MCP23017` I2C 16-bit GPIO expander** — Safety valve if a Pico ever runs out of pins after adding OLED + joystick + extra relays.
- [ ] **`SW-420` vibration sensor or `MPU6050` IMU** — Experiment with press-stroke rhythm / anomaly detection.
- [ ] **`DS3231` I2C RTC module** — Accurate offline timestamps for Uncoupled standalone logging.
- [ ] **Compact `12V → 5V` buck converter** — Handy if you later run a single `12V` PSU for motors + step down to `5V` for Picos/Pi.
- [ ] **Inline panel-mount fuse holder + `22 mm` illuminated start/stop pushbuttons** — Real cockpit feel for the future control box!
