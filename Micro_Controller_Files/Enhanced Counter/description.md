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
  - **Limit switches (`use_limit_switches`):** `Extend` (`GP6`) & `Retract` (`GP7`) — Retract triggers a `300 ms` vibrator pulse; mid-stroke timer (both switches open) latches **Binding** after `BIND_MS`.
  - **Primer LDR watchdog (`use_primer_ldr`):** `GP26` ADC divider (`3.3V` + `10 kΩ`; dark = full, light = low) — auto-clearing **Low** caution + latched **Empty** warning.
  - **Vibrators (`use_vibrators`):** Primer (`GP2`), Powder (`GP3`), manual hold buttons (`GP10` / `GP11`). When `use_limit_switches = false`, every count increase automatically pulses both vibrators (`300 ms`); does not fire on Reset.
  - **Alarms (`use_primer_ldr` or `use_limit_switches`):** Latch Reset (`GP14`), Mute toggle (`GP13`), Active Buzzer (`GP21`).

## USB Serial Protocol
- **Pico → Pi (sent on change):**
  `STATE:{"count":42,"primer_low":0,"primer_empty":0,"binding":0,"muted":0}`
- **Pi → Pico commands:**
  - `GET_STATE` — requests an immediate `STATE:` push
  - `RESET` — zeroes the counter
  - `RESET_LATCH` — clears `binding`, `primer_low`, and `primer_empty`
  - `BUZZ_PRIMER:<0|1>` / `BUZZ_POWDER:<0|1>` — remote hold buttons from the GUI
  - `SET_CONFIG:{...}` — validates & saves `counter_settings.json` to flash and **auto-reboots** (`machine.reset()`) into the new mode
  - `REBOOT` — remote Pico reset

## Current Test Timings
*(Bench-test values — remember to raise before live press use!)*
- `BIND_MS = 4_000` (4 s) | `PRIMER_LOW_MS = 3_000` (3 s) | `PRIMER_EMPTY_MS = 6_000` (6 s)
