# Counter Module — **V1 (Legacy / Archived)**

> **Version:** **V1 (no longer actively developed).** Kept for reference and fallback.
> For the current configurable press counter (**Basic / Turret / IR + Vibrators / Enhanced**), use **[`../Enhanced Counter/`](../Enhanced%20Counter/) (V2)**.

## What is it?
The original standalone Raspberry Pi Pico press counter with a **20×4 I2C LCD**, a physical count button, and a physical reset button. The Pico keeps a local count and syncs events (`PRESS` / `RESET`) over USB serial with the NiceGUI dashboard.

## Controls
- **Count button (`GP14`, active-low `PULL_UP`):** Triggered by a microswitch mounted to the ram or handle. Increments the local LCD count and sends `PRESS` to the GUI.
- **Reset button (`GP17`, active-low `PULL_UP`):** Resets both the Pico LCD and the GUI counter to `0` (`RESET`). Clicking **Reset** in the GUI also zeroes the Pico.

## How it works & current limitation
A microswitch on the press ram/handle counts mechanical strokes rather than finished rounds — depending on the press (for example, a progressive press with 4 stations), stroke counts can run ahead of actual dropped rounds during setup or clearing. The shared reset button lets you zero both counters once rounds start dropping.
