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
