# Learning Notes & Design Reference

Plain-English reminders for future me — why the code is shaped this way, quirks that are easy to forget, and ideas for future upgrades.

---

## 1. Server-Level vs. Page-Level in NiceGUI

- **Server-level (outside `@ui.page("/")`)** runs **once** when Python starts and is **shared** across every connected device (your tablet, your son's tablet, phone, desktop).
  - Put hardware connections (`serial_bridge`), API routes (`/api/...`), and shared state (`counter_state`, future `warning_state`) here.
- **Page-level (inside `@ui.page("/")`)** runs **fresh for every browser tab** that connects.
  - Put widgets, `load_settings()`, and per-tab callbacks here.
  - Because `counter_state` is server-level, **every open tablet automatically sees the exact same live count** — and resetting from the Pico or any tablet resets all of them.

---

## 2. Shared State Pattern for Warnings (`warning_state`)

Right now each `status_button()` keeps its `latched` / `signal_active` flags privately inside its own tab. When real sensors are wired up, copy the exact same server-level dict pattern used by `counter_state`:

```python
warning_state = {
    "low_cases": False,
    "low_powder": False,
    "low_primers": False,
    "low_bullets": False,
    "binding": False,
}
```

- Sensor events update `warning_state` once on the server.
- Every open device displays the same live red/green state, and clearing a warning on one screen clears it on all of them.
- Each warning already has its own toggle in `modules/settings_store.py` (`WARNING_OPTIONS`), so disabled warnings can skip both UI rendering and future sensor interlocks cleanly.

---

## 3. Polling vs. Callbacks (Push / "Pub-Sub")

Why `main.py` currently uses `ui.timer(0.1, poll_counter)`:
1. **Thread boundary:** `SerialCounterBridge` reads the Pico on a background thread; NiceGUI browser widgets shouldn't be mutated directly from another thread.
2. **Multi-tab boundary:** Server-level callbacks don't automatically know which browser tabs are currently open.

**Why a tight loop without `sleep()` freezes a Pi:**
An un-throttled `while True:` polling loop (or high-frequency software PWM) runs as fast as the CPU allows and pins a core at 100%. Always include a `sleep()` when polling, use **hardware PWM** instead of software PWM when available, or prefer **event-driven callbacks / IRQs**.

**Future upgrade — pure push / pub-sub (zero polling):**
1. Keep a server-level set: `state_listeners = set()`.
2. Each browser tab subscribes its `sync_ui()` callback when `@ui.page("/")` loads, and unsubscribes on disconnect (`ui.context.client.on_delete(...)`).
3. When the Pico thread or `/api/...` changes `counter_state` or `warning_state`, schedule each listener safely on NiceGUI's main event loop (e.g. `loop.call_soon_threadsafe(...)`).
- Result: instant updates across all open tablets, zero polling timers sitting idle.

---

## 4. MicroPython: `boot.py` vs. `main.py`

1. **`boot.py` runs FIRST** on every power-up or wake from deep sleep.
   - Use for quick, low-level setup (disable debug spam, clock speed, Wi-Fi/WebREPL). Keep it short and rock-solid — if it hangs, reaching the REPL is awkward.
2. **`main.py` runs SECOND**, right after `boot.py` finishes.
   - Put your actual project code here (buttons, LEDs, LCD, sensors, USB serial loop).
3. **REPL (`>>>`)** opens automatically when `main.py` exits or you press `Ctrl+C`.

---

## 5. Hardware Inputs: `gpiozero` vs. MicroPython `Pin` & IRQ

`gpiozero` only runs on Raspberry Pi Linux — on a Pico / Nano ESP32 you use `machine.Pin`.

| Concept | `gpiozero` (Pi) | MicroPython (Pico / Nano ESP32) |
| --- | --- | --- |
| Pull-up button (active-low) | `Button(14)` *(default pull-up)* | `Pin(14, Pin.IN, Pin.PULL_UP)` *(pressed = `0`)* |
| Pull-down button (active-high) | `Button(14, pull_up=False)` | `Pin(14, Pin.IN, Pin.PULL_DOWN)` *(pressed = `1`)* |
| Event callback (IRQ) | `btn.when_pressed = fn` | `btn.irq(handler=fn, trigger=Pin.IRQ_FALLING, hard=False)` |
| Detach callback | `btn.when_pressed = None` | `btn.irq(handler=None)` |

- **Polling:** keeps asking *"is the button pressed yet?"* every 10–20 ms (always sleep!).
- **IRQ (Interrupt Request):** tells the chip *"tap me on the shoulder ONLY when the pin changes!"*
- Use `hard=False` on MicroPython IRQs so normal Python code can run safely.
- **Debounce:** `time.ticks_ms()` + `time.ticks_diff(now, changed) >= 40` handles millisecond counter wrap-around safely.

---

## 6. Python Quirks Cheat-Sheet

- **Dict "box" trick (`counter_state = {"count": 0}`):** dicts are mutable, so functions can change `counter_state["count"]` without `global`/`nonlocal`, and passing the dict shares the *same* box instead of a stale number copy.
- **Callbacks without `()`:** `on_click=reset_counter` passes the function to run *later*. Adding `()` runs it immediately during setup!
- **Loop closure capture (`lambda label=label:`):** without `label=label`, every button in a `for` loop uses the *last* value from the loop when clicked.
- **`type(x) is int` vs. `isinstance(x, int)`:** in Python, `bool` is a subclass of `int` (`isinstance(True, int)` is `True`!). Use `type(value) is not type(default)` when validating settings or JSON `0`/`1` values.
- **Always `.copy()` default dicts:** prevents accidentally overwriting `DEFAULT_SETTINGS`.
- **Anchored paths:** `Path(__file__).resolve().parent` always points to the script's folder, no matter which directory your terminal is in.
- **`time.monotonic()` for timeouts:** never jumps backward/forward when NTP syncs the clock (unlike `time.time()`).
- **`for ... else:`:** the `else:` block runs *only* if the loop finished without hitting `break`.
- **Atomic file saves:** write to `.tmp`, then `os.replace()` / `temp.replace()` so a crash mid-write can't corrupt JSON/CSV files.
- **Python 3 `with lock:`:** auto-releases a `threading.Lock()` even if an error happens inside the block.
- **Tkinter image GC trap:** keep `widget.image = photo` so Python's garbage collector doesn't erase displayed images.
- **`sys.orig_argv[1:]` (Python 3.10+):** preserves `-m` when restarting a module launched with `python3 -m ...`.
- **`.gitignore` gotcha:** `.gitignore` only ignores *untracked* files. Run `git rm -r --cached <path>` to stop tracking files committed before the rule existed.
- **Chained comparisons:** `8_000 <= reading <= 20_000` checks if `reading` is in the middle (`reading > 8_000 >= 20_000` means `(reading > 8_000) and (8_000 >= 20_000)`, which is always `False`!).

---

## 7. Control Flow: `if`, `elif`, `else`, and `match / case`

### `if` vs. `elif` vs. `else`
- **Separate `if` + `if` (independent):** Python checks **every** `if`, even if the earlier one was `True`.
  - Use when **multiple things can be true at the same time** (e.g., checking two separate buttons or two independent relays).
- **`if` + `elif` ("else if", mutually exclusive):** Python picks the **first** `True` branch and skips the rest.
  - Use when **only one zone or state applies** (e.g., Dark / Ambient / Bright on an LDR).
- **`else:` (catch-all):** max one at the end; runs only if every `if`/`elif` above was `False`.
- **Why multi-relay code needed every combo:** with two independent inputs (`ldr1`, `ldr2`), writing separate `if`s can fight over the same relays, whereas `if / elif / else` guarantees exactly one state wins — *or* even cleaner, control each relay with its own independent `if/else` (`if ldr1_dark: relay1.on() else: relay1.off()`).

### `match` / `case` (Python 3.10+, like C/Arduino `switch` / `case`)
Use `match / case` when comparing **one variable** against several exact values or patterns:

```python
match command:
    case "PING":
        print("PONG")
    case "LED ON" | "ON":       # `|` means OR — either string matches!
        led.on()
    case "LED OFF" | "OFF":
        led.off()
    case _:                     # `_` is the wildcard catch-all (like `else:`)
        print("Unknown command:", command)
```

- **How it reads:** Python checks each `case` top to bottom, runs the **first** match, and stops (no `break` needed — unlike C/Arduino!).
- **Bonus trick — guard with `if`:** `case x if x < 8_000: ...` matches only if the condition is also `True`.
- **MicroPython heads-up:** `match / case` is **not** supported on MicroPython yet (Pico will throw `SyntaxError`) — use `if / elif / else` on the Pico, and `match / case` in regular Python 3.10+ on the Pi!

### Quick one-liner ("ternary")
For short either/or choices:
```python
label = "PRESSED" if pressed else "RELEASED"
```

---

## 8. Hardware Lessons from the Bench

- **`RP2350-E9` silicon erratum (Pico 2 / Pico 2 W):** internal `Pin.PULL_DOWN` can latch at ~2.1–2.2V (stuck reading `1`) after a pin is driven to `3.3V` and released.
  - **Fix 1 (best):** use **`Pin.PULL_UP`** + switch to **`GND`** (active-low: `pressed = (btn.value() == 0)`). Completely immune to E9, and safer on metal frames since switch wires only carry `GND`.
  - **Fix 2:** keep `Pin.PULL_DOWN` + add an external **`4.7kΩ–10kΩ`** resistor from the GPIO pin to `GND`.
- **LDR voltage divider (`3.3V` → LDR → `GP26` → `R_fixed` → `GND`):**
  - Pick `R_fixed` roughly halfway between dark and light resistance (`10 kΩ` is the sweet spot for most hobby LDRs).
  - Always feed from **`3.3V` (Pin 36)** — never `5V`.
  - Use **hysteresis (deadband)** (two thresholds, e.g. `ON < 8_000`, `OFF > 13_000`) so relays never chatter near the boundary.
  - Remember: in MicroPython, `read_u16()` must be called **inside** `while True:` to get fresh readings!
- **REPL vs. USB serial app:** a Pico only has **one** USB serial port (`/dev/ttyACM0`). Disconnect MicroPico/REPL before running the Pi's GUI app, and wire a momentary button between **`RUN` (Pin 30)** and **`GND` (Pin 28)** for painless hard resets.
- **RGB LED & PWM shutdown quirk (RP2040 / RP2350):** `pwm.deinit()` alone can leave an LED glowing after `Ctrl+C`. Reclaim the pins as `Pin(gp, Pin.OUT, value=0)` right after `.deinit()` in `finally:` so they turn stone-cold off.
- **Check cheap clone modules with your own eyes:** Some `HW-478` / `KY-016` RGB boards ship **without** onboard current-limiting resistors — add `220 Ω–330 Ω` on R/G/B if you don't see SMD resistors. On classic `5V` `HC-SR04` sensors, always put a **voltage divider or logic level shifter** on `ECHO` so `5V` never hits a Pico GPIO, and cap `MAX_VALID_CM` so wall/ceiling echoes register as out-of-range (`fault`) instead of `0%` empty!
- **Cheap USB webcams (`onn` / Sonix `3938:1300`) gotchas:**
  - **Duplicate fake serial (`SN0001`):** Identical cameras overwrite each other inside `/dev/v4l/by-id/`. Use **`/dev/v4l/by-path/`** so each camera stays pinned to its physical USB port.
  - **Pi 4 single USB 2.0 bus (`480 Mbps`):** All 4 USB ports share one USB 2.0 controller for USB 2.0 cams. Request **`MJPG`** (not default raw `YUYV`) so two cams share bandwidth cleanly.
  - **Random `saturation = 0` (grayscale):** Force `cv2.CAP_PROP_SATURATION = 64` on connect so a camera can't come up in black & white.
  - **Intermittent `VIDIOC_STREAMON: Protocol error`:** Confirmed on **both** `onn` units across multiple USB ports (meanwhile a 6-year-old $20 USB microscope connected first try every time!). Mitigated with a 3-attempt retry + warm-up read in `Camera.connect()` and 10-frame retry in `read_camera()`. When buying final borescopes/microscopes, look for **`UVC` + `MJPEG`** from reputable brands (e.g., Teslong / Logitech).
  - **Motion blur:** Frame rate ≠ shutter speed — indoor auto-exposure slows the shutter down. Adding bright LED light at the work area freezes motion crisp!
- **Arduino C++ vs. MicroPython modularity:** C++ compiles multiple header/source files into **one binary** flashed to the chip, whereas MicroPython copies each raw `.py` file individually onto the Pico's filesystem. Keeping each Pico's firmware self-contained (with `USE_*` toggles driven by a JSON settings file, only splitting out big shared drivers like `lcd_2004.py`) avoids upload clutter and lets one tested file serve Basic, Turret, and Progressive presses!
- **Remote Pico reboot (`machine.reset()`):** After saving new pin-affecting settings over USB serial (`SET_CONFIG:`), wait ~`150 ms` (`sleep_ms(150)`) so your `print()` flushes, then call `machine.reset()`. `PicoSerialBridge`'s reconnect loop automatically picks the board back up ~1–2 seconds later!

---

## 9. NiceGUI Basics Cheat-Sheet

Plain-English guide to how NiceGUI builds screens and talks to your Python code:

### Building the layout (`with ...:`)
- Anything indented inside a `with` block lives **inside** that container on screen:
  - `with ui.card():` — draws a card box around the widgets inside.
  - `with ui.row():` — lines widgets up side by side.
  - `with ui.column():` — stacks widgets top to bottom.
- Put `return ...` **outside** (unindented below) the `with` block so it's obvious the layout is done before returning.

### `.classes(...)` vs. `.props(...)`
- **`.classes(...)`** controls **look & layout** (Tailwind CSS): width (`w-40`), height (`h-48`), spacing (`gap-3`), centering (`items-center justify-center`), text size (`text-2xl`), and `select-none` (stops tablet long-press from highlighting text).
- **`.props(...)`** controls **widget behavior/options** (Quasar): e.g. `"vertical reverse label"` on a `ui.slider` flips it upright and shows the bubble readout.

### Events & What `e` Is
- **`on_click=`** fires once when a button is tapped (good for Reset or Save).
- **`on_change=`** fires whenever a slider or switch moves. NiceGUI hands your callback an **event envelope (`e`)**, and **`e.value`** is the new value inside it (a number for a slider, `True`/`False` for a switch).
- **`.on("event_name", fn)`** attaches lower-level browser events — great for momentary **press-and-hold** buttons (like **Feed**):
  - Mouse: `mousedown` (ON), `mouseup` (OFF), `mouseleave` (safety OFF if cursor slides off).
  - Tablet/phone touch: `touchstart` (ON), `touchend` (OFF), `touchcancel` (safety OFF if OS interrupts the touch).
  - Add `select-none` in `.classes(...)` so holding your finger down doesn't highlight the button label.

### Data Binding (auto-sync inside one card)
- `label.bind_text_from(slider, "value", backward=lambda v: f"{v:.0f}%")` keeps a label automatically synced to a widget — no manual update code needed (`backward=` formats the raw value before displaying).
- `slider.bind_enabled_from(toggle, "value")` locks/unlocks one widget based on another (handy for UI demos — leave it *off* when you want to adjust motor speed while Auto is still off!).

### Setter Closures ("Remote Controls")
- A function that builds a card can define inner functions like `set_speed(new_value)` and `return set_speed, set_auto`.
- Those returned functions aren't values — they're **remote controls** that still "remember" the slider and switch inside that specific card, so `main.py` can move them later when a physical button changes on the Pico.
- **Anti-ping-pong rule:** calling `slider.set_value(...)` from Python still fires `on_change`! In `main.py`, compare against the current `feeder_state` before sending over USB serial so a hardware update doesn't echo straight back to the Pico.

### Quick `step` note
- On `ui.slider(min=0, max=100, step=1, ...)`, `step=1` gives fine control from the GUI (the Pico accepts any `0–100` integer); `step=5` matches the physical `+5`/`-5` breadboard buttons and sends fewer updates while dragging.

---

## 10. Project Coding Conventions & Docstring Style

So you can drop back into any file after a weekend of chickens, fence building, or fishing and immediately know what everything does:

### File Section Banners (`# ====`)
Group every Python / MicroPython file into predictable top-to-bottom sections (matching all 3 Pico `main.py` files):
```python
# =============================================================================
# CONFIGURATION & CONSTANTS
# =============================================================================
```
Typical order: **Module docstring** → **Imports** → **Configuration & Constants (incl. Pin Map)** → **Helpers (Settings / DB / Hardware)** → **UI Builders or Initial Runtime State** → **Main Loop / `@ui.page("/")`** → **`if __name__ == "__main__":` / `finally:` cleanup**.

### Naming Conventions
- **Files, functions, variables:** `snake_case` (`open_database`, `cartridge_select`, `bullet_feeder_speed_pct`)
- **Constants (unchanged at runtime):** `UPPER_SNAKE_CASE` (`DB_PATH`, `BENCH_COLUMNS`, `PWM_MAX_DUTY`)
- **Classes:** `PascalCase` (`PicoSerialBridge`, `I2cLcd`)
- **Spell out cryptic abbreviations:** prefer `open_database()` over `get_conn()`, `bullet_feeder_speed_pct` over `bullet_pct`, `delete_button` over `del_btn`. *(Short words that are already crystal clear in context — like `fetch_rows()` or `fetch_stats()` inside a single-table module — are totally fine!)*
- **Helpful action prefixes:**
  - `fetch_*` → reads data from SQLite / source
  - `build_*` → draws a NiceGUI widget/card/dialog and returns helper callbacks
  - `handle_*` → runs when a button is clicked or an event fires
  - `refresh_*` → updates widgets already on screen
  - `is_*` / `use_*` → `True`/`False` boolean flags

### `"""Docstrings"""` vs. `# Comments`
- **`"""Docstring"""` (first line inside a file, `def`, or `class`):** Official placard saying **what** it does. Python stores it on the function so **VS Code shows it as a hover tooltip everywhere it's called!**
- **`# Comment` (anywhere else):** Sticky note explaining **why** a tricky line works that way, plus **inline value ranges/units**:
  ```python
  duty_cycle = 0  # 0–65535 (0 = off, 65535 = max speed)
  ```

### VS Code Rename Tip (`F2`)
Click any function, constant, or variable name and press **`F2`** (**Rename Symbol**) — VS Code safely renames the definition *and* every call site across the file (no broken find-and-replace accidents!).

