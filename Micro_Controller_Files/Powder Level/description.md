# Powder Level Sensor & Alarm

## What is it:
A standalone MicroPython powder-hopper level gauge and alarm built for a Raspberry Pi Pico (with non-blocking USB serial sync to the NiceGUI dashboard). It measures distance down to the powder surface, smooths readings with a rolling average, displays the current zone on an RGB LED, drives an optional active buzzer with a hardware mute toggle, and saves calibration/threshold settings to `powder_settings.json` on the Pico's flash.

> **Inspired by / Credits:** Written from scratch in MicroPython, inspired by **Nathan Darnell**'s hopper level gauge & alarm project:
> https://github.com/nathandarnell/Reloading-Powder-Hopper-Level-Gauge-and-Alarm

## Hardware & Pinout
*(See `../Wiring.md` for full wiring details.)*
- **`HC-SR04` Ultrasonic Distance Sensor** *(powered from `5V` through a logic level shifter for `3.3V` Pico safety)*:
  - `TRIG` → `GP16`
  - `ECHO` → `GP17`
- **`HW-478` Common-Cathode RGB LED** *(use external `220 Ω–330 Ω` resistors on R/G/B if no SMD resistors are present on the PCB)*:
  - Blue → `GP18`
  - Red → `GP19`
  - Green → `GP20`
- **2-Color Red/Green Latch Status LED** *(common cathode `-`, `220 Ω` resistor on each anode leg)*:
  - Green → `GP0` *(solid Green = alive & no latch)*
  - Red → `GP1` *(blinking Red = unacked latch, solid Red = acked latch)*
- **Active Buzzer (active-high)** → `GP27`
- **Mute Toggle Switch (active-low, `PULL_UP`)** → `GP13`
- **`KY-004` Reset / Acknowledge Button (active-low, `PULL_UP`)** → `GP12`

## How It Works
- **Measurement & Smoothing:** Sends one ultrasonic ping every `60 ms` and keeps a rolling 5-sample average mapped between `empty_cm` (`0%`) and `full_cm` (`100%`) from `powder_settings.json`.
- **Hysteresis (`HYST_PCT = 3`):** Prevents boundary chatter and repeated beeps when the level hovers near a zone threshold.
- **Zones & Alarms:**
  - **Green (`>= yellow_pct`, default `40%`):** Normal operation, quiet, resets caution flags.
  - **Yellow (`red_pct` to `yellow_pct`, default `10–40%`):** Auto-clearing caution — emits a single non-blocking double-beep on entry (suppressed while a Red latch is active/acked).
  - **Red (`< red_pct`, default `10%`):** Warning — after `red_alarm_s` (default bench test: `3` s; operational: `10–30` s), latches a steady audible alarm until acknowledged & cleared via `GP12` or clicking `Low Powder` in the GUI.
  - **Blue (`dist is None` / `> max_valid_cm` for `500 ms`):** Out-of-range / lid-open fault. Pauses the Red countdown and silences the buzzer while out of range (if an alarm was already latched, it resumes once a valid echo returns).
- **Two-Stage Master Caution Reset (`GP12` / GUI `Low Powder`):** Press 1 while still empty acknowledges & silences both Red and Yellow beeps while keeping the latch ON (status LED turns solid Red). Press 2 after refilling clears the latch back to solid Green.
- **Mute Switch (`GP13`):** Silences the buzzer without clearing the visual LED or latched alarm.
- **Clean Shutdown:** On `Ctrl+C`, turns off the buzzer, status LED, and RGB LED, calls `.deinit()` on all three PWM channels, and reclaims `GP18–20` as `Pin.OUT, value=0` so the LED never stays stuck on.

## USB Serial Protocol
- **Pico → Pi (sent on change OR every `2 s` heartbeat so boot/reconnect never sticks Blue):**
  `STATE:{"powder_pct":62,"powder_zone":"ok","powder_alarm":0,"powder_muted":0,"powder_acked":0}`
- **Pi → Pico commands:**
  - `GET_STATE` — requests an immediate `STATE:` push
  - `RESET_LATCH` — two-stage acknowledge / clear for `red_alarm`
  - `SET_CONFIG:{...}` — validates & saves `powder_settings.json` (`empty_cm`, `full_cm`, `max_valid_cm`, `yellow_pct`, `red_pct`, `red_alarm_s`) live with **no reboot**
  - `REBOOT` — remote Pico reset

## Planned Upgrades
- Swap `HC-SR04` for a short-range `VL6180X` / `VL53L0X` I2C laser Time-of-Flight (ToF) sensor (better narrow-hopper accuracy, no blind zone).
- Add an OLED display + 5-way / analog joystick local calibration menu (center = open/save/exit, up/down = navigate & adjust, left/right = select/back).
