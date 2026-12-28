# Enhanced Counter & Press Monitor — **V2 (Current / Main)**

> **Version:** **V2** — replaces `../Counter/` (**V1**, legacy). All future counter updates go here.

## What is it?
A single, configurable MicroPython firmware for a Raspberry Pi Pico that adapts to **every style of reloading press** — from a simple basic counter to an auto-indexing turret or full progressive press — just by toggling feature flags in `counter_settings.json` (no code edits required!).

Unused modules are **never initialized**, so disabled GPIOs stay completely free and untouched.

## Presets (`counter_settings.json`)
| Preset | `use_ir_drop_sensor` | `use_limit_switches` | `use_primer_ldr` | `use_vibrators` |
| :--- | :---: | :---: | :---: | :---: |
| **Basic Counter** *(default)* | `false` | `false` | `false` | `false` |
| **Turret Counter** | `false` | `false` | `true` | `true` |
| **IR + Vibrators** | `true` | `false` | `true` | `true` |
| **Enhanced / Progressive** | `true` | `true` | `true` | `true` |

## Hardware & Pinout
*(See `../Wiring.md` §2 for full wiring details.)*
- **Always active:**
  - `20×4 I2C LCD`: `GP4` (SDA), `GP5` (SCL), `0x27`
  - **Count Reset button (`PULL_UP`)**: `GP17`
- **Conditional (only initialized when enabled):**
  - **Count source:** `KY-032` 38 kHz IR sensor on `GP16` (`Pin.IRQ_FALLING`, `DEBOUNCE_MS = 200`) when `use_ir_drop_sensor = true`; otherwise manual button on `GP8`.
  - **Limit switches (`use_limit_switches`):** `Extend` (`GP6`) & `Retract` (`GP7`) — Retract triggers a configurable vibrator pulse (`vib_pulse_ms`); mid-stroke timer (both switches open) latches **Binding** after `bind_s`.
  - **Primer LDR watchdog (`use_primer_ldr`):** `GP26` ADC divider (`3.3V` + `10 kΩ`; dark = full, light = low) — auto-clearing **Low** caution (`primer_low_s`) + latched **Empty** warning (`primer_empty_s`).
  - **Vibrators (`use_vibrators`):** Primer (`GP2`), Powder (`GP3`), manual hold buttons (`GP10` / `GP11`). When `use_limit_switches = false`, every count increase automatically pulses both vibrators (`vib_pulse_ms`); does not fire on Reset.
  - **Alarms (`use_primer_ldr` or `use_limit_switches`):** Two-stage Master Caution Reset / Ack (`GP14`), Mute toggle (`GP13`), Active Buzzer (`GP21`).

## USB Serial Protocol
- **Pico → Pi (sent on change):**
  `STATE:{"count":42,"primer_low":0,"primer_empty":0,"primer_acked":0,"binding":0,"binding_acked":0,"muted":0}`
- **Pi → Pico commands:**
  - `GET_STATE` — requests an immediate `STATE:` push
  - `RESET` — zeroes the counter
  - `RESET_LATCH` — two-stage Master Caution Reset evaluated independently per fault (press 1 while faulted = acknowledge/silence that fault, keeping its latch & `[ACK]` LCD tag ON; press 2 after cleared = clear that latch)
  - `BUZZ_PRIMER:<0|1>` / `BUZZ_POWDER:<0|1>` — remote hold buttons from the GUI
  - `SET_CONFIG:{...}` — validates & saves `counter_settings.json` to flash; **timings apply live (no reboot)**, and the Pico auto-reboots **only** when a `use_*` feature toggle changes
  - `REBOOT` — remote Pico reset

## Configurable Timings (`counter_settings.json`)
*(Bench-test defaults shown — adjust live from GUI Settings before live press use!)*
- `vib_pulse_ms`: `300` ms (min `50` ms)
- `bind_s`: `4` s *(operational: `10–15` s)*
- `primer_low_s`: `3` s *(operational: `60–120` s)*
- `primer_empty_s`: `6` s *(operational: `120–240` s, must be `> primer_low_s`)*
