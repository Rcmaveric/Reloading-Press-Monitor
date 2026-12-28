# Dual-Channel Feeder Motor Controller

## What is it?
A configurable 1- or 2-channel DC motor controller for the **Case Feeder** and **Bullet Feeder** running on a Raspberry Pi Pico (`e665983523915d36`). It drives PWM speed outputs, supports both manual **Feed** and **Auto** mode, stores config & speeds persistently in `feeder_settings.json` on flash, and syncs live over non-blocking USB serial with the NiceGUI dashboard.

> **Heads up — Default speed is `0%`!** On first boot (or after deleting `feeder_settings.json`), `case_speed_pct` and `bullet_speed_pct` safely default to **`0%`**. Even **Manual Feed** won't spin a motor until you bump the speed up with the `+5%` button or the GUI slider!

## Configurable Channel Modes (`feeder_settings.json`)
Disabled channels never initialize their GPIO pins (their LEDs stay off and serial commands for them are ignored):
- **Progressive Press (both on):** `use_case_feeder: true`, `use_bullet_feeder: true`
- **APP Mass Case Prep:** `use_case_feeder: true`, `use_bullet_feeder: false`
- **APP Mass Cast Bullet Sizing:** `use_case_feeder: false`, `use_bullet_feeder: true`

## Controls & Indicators
Each enabled feeder has its own active-low momentary buttons and 3 discrete status LEDs (one lit at a time):
- **Speed `+5%` / `-5%`:** Adjusts PWM duty cycle (auto-saved to flash 2 seconds after the last press).
- **Manual Feed:** Runs the motor at the set speed while held — works anytime, even during a shutdown latch, to jog or clear jams.
- **Auto toggle:** Enables or disables automatic LDR-controlled feeding.
- **Per-channel Status LEDs:**
  - **Case:** Green `GP15` *(not `GP20` — `GP20` is Case motor PWM!)*, Yellow `GP19`, Red `GP18`
  - **Bullet:** Green `GP16`, Yellow `GP0`, Red `GP1`
  - **States:** solid **Green** = active & clear | solid **Yellow** = low caution | blinking **Red** = empty (unacked) | solid **Red** = empty (acked)
- **Shared Reset / Acknowledge (`GP12`):** Two-stage Master Caution evaluated **independently per channel**.
- **Optional Buzzer Mute toggle (`GP13`):** Enables or silences the active buzzer (`GP21`).

## How it works
Each feeder uses a **photoresistor (LDR) voltage divider** (`3.3V` + `10 kΩ`) paired with an LED to form a simple, repeatable break beam.

- **Beam unbroken (needs feed):** Runs the motor in Auto mode (when speed > `0%`).
- **Beam broken (tube full):** Stops the motor.
- **Two-stage watchdog (with hysteresis & configurable `low_s` / `empty_s`):**
  - **Yellow (Low caution):** Slow buzzer chirp while Auto keeps running. **Auto-clears** once refilled.
  - **Red (Empty warning / shutdown):** Replaces Yellow, sounds a faster buzzer pulse, stops Auto mode on that feeder, and **stays latched** until corrected and cleared.
  - **Independent per-channel Ack:** Press Reset once while a channel is still empty to silence **that** channel's buzzer (`case_acked` / `bullet_acked`) while keeping its Red latch ON — the **other** channel can still chirp Yellow or sound Red! Press Reset again after refilling a channel to clear it back to Green.

## USB Serial Protocol
- **Pico → Pi (sent on change):**
  `STATE:{"use_case_feeder":1,"use_bullet_feeder":1,"case_pct":20,"case_auto":0,"case_low":0,"case_empty":0,"case_acked":0,"bullet_pct":25,"bullet_auto":0,"bullet_low":0,"bullet_empty":0,"bullet_acked":0}`
- **Pi → Pico commands:**
  `GET_STATE`, `RESET_LATCH`, `REBOOT`, `CASE_SPEED:<0-100>`, `BULLET_SPEED:<0-100>`, `CASE_AUTO:<0|1>`, `BULLET_AUTO:<0|1>`, `CASE_FEED:<0|1>`, `BULLET_FEED:<0|1>`, `SET_CONFIG:<json>` *(live for `low_s`/`empty_s`; auto-reboots only when `use_case_feeder`/`use_bullet_feeder` changes)*
