# Dual-Channel Feeder Motor Controller

## What is it?
A dual-channel DC motor controller for the **Case Feeder** and **Bullet Feeder** running on a Raspberry Pi Pico. It drives PWM speed outputs, supports both manual **Feed** and **Auto** mode, stores speeds persistently in `feeder_settings.json` on flash, and syncs live over non-blocking USB serial with the NiceGUI dashboard.

## Controls
Each feeder has its own active-low momentary buttons:
- **Speed `+5%` / `-5%`:** Adjusts PWM duty cycle (auto-saved to flash 2 seconds after the last press).
- **Manual Feed:** Runs the motor while held — works anytime, even during a shutdown latch, to jog or clear jams.
- **Auto toggle:** Enables or disables automatic LDR-controlled feeding.
- **Shared Reset Latch (`GP12`):** Clears shutdown latches on both feeders.
- **Optional Buzzer Mute toggle (`GP13`):** Enables or silences the active buzzer (`GP21`).

## How it works
Each feeder uses a **photoresistor (LDR) voltage divider** (`3.3V` + `10 kΩ`) paired with an LED (optionally on a dimmer) to form a simple, repeatable break beam.

- **Beam unbroken (needs feed):** Runs the motor in Auto mode.
- **Beam broken (tube full):** Stops the motor.
- **Two-stage watchdog (with hysteresis):**
  - **Yellow (Low caution):** Slow buzzer chirp while Auto keeps running. **Auto-clears** once refilled.
  - **Red (Empty warning / shutdown):** Replaces Yellow, sounds a faster buzzer pulse, stops Auto mode on that feeder, and **stays latched** until corrected and Reset Latch is pressed. Manual Feed remains available.

## USB Serial Protocol
- **Pico → Pi (sent on change):**
  `STATE:{"case_pct":20,"case_auto":0,"case_low":0,"case_empty":0,"bullet_pct":25,"bullet_auto":0,"bullet_low":0,"bullet_empty":0}`
- **Pi → Pico commands:**
  `GET_STATE`, `RESET_LATCH`, `CASE_SPEED:<0-100>`, `BULLET_SPEED:<0-100>`, `CASE_AUTO:<0|1>`, `BULLET_AUTO:<0|1>`, `CASE_FEED:<0|1>`, `BULLET_FEED:<0|1>`
