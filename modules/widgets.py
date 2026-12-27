"""Reusable NiceGUI card widgets (counter, display, progress, logo, status)."""

from nicegui import ui


def counter_card(
    title,
    value="0000",
    width="w-48",
    text_size="text-5xl",
    on_reset=None,
    on_buzz_primer=None,
    on_buzz_powder=None,
):
    def add_hold_button(label, callback):
        btn = ui.button(label).classes("w-full select-none")
        btn.on("mousedown", lambda: callback(True))
        btn.on("mouseup", lambda: callback(False))
        btn.on("mouseleave", lambda: callback(False))
        btn.on("touchstart", lambda: callback(True))
        btn.on("touchend", lambda: callback(False))
        btn.on("touchcancel", lambda: callback(False))

    with ui.card().classes(f"{width} items-center justify-center gap-2"):
        ui.label(title)
        value_label = ui.label(value).classes(text_size)
        ui.separator()
        ui.button("Reset", on_click=on_reset).classes("w-full")
        if on_buzz_primer is not None:
            add_hold_button("Buzz Primer", on_buzz_primer)
        if on_buzz_powder is not None:
            add_hold_button("Buzz Powder", on_buzz_powder)
    
    def set_value(new_value):
        value_label.set_text(f"{int(new_value):04d}")

    return set_value

def display_card(title, value, width="w-48", text_size="text-3xl"):
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.label(title)
        ui.label(value).classes(text_size)


def progress_card(title, value, width="w-48", text_size="text-3xl"):
    """Progress gauge card returning a set_value(fraction) closure (0.0 to 1.0)."""
    value = max(0.0, min(1.0, float(value)))
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.label(title)
        value_label = ui.label(f"{value:.0%}").classes(text_size)
        with ui.row().classes("w-full h-44 items-center justify-center"):
            bar = ui.linear_progress(
                value=value, show_value=False, size="48px"
            ).classes("w-40 -rotate-90 rounded")

    # Closure pattern (same as counter_card) so main.py can update the gauge
    # live when the Powder Level Pico pushes a new reading.
    def set_value(new_value):
        clamped = max(0.0, min(1.0, float(new_value)))
        value_label.set_text(f"{clamped:.0%}")
        bar.set_value(clamped)

    return set_value


def button_card(title, button_text, width="w-48", action=None):
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.label(title)
        ui.button(button_text, on_click=action)


def logo_card(image_path, width="w-48", fit="fit=contain", size="w-full"):
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.image(image_path).classes(size).props(fit)


def camera_panel(title, image_path, width="w-[360px]", image_classes="w-80 h-64 object-contain"):
    """Legacy/mock camera card with a working Enable switch and Capture button."""
    with ui.card().classes(f"{width} items-center justify-start gap-3 p-3"):
        ui.label(title).classes("text-lg font-medium")

        ui.image(image_path).classes(image_classes)

        status = ui.label("Status: Enabled").classes("text-sm")

        # NiceGUI passes an event object `e` to on_change callbacks; `e.value`
        # holds the new switch state (True/False).
        def toggle_camera(e):
            state = "Enabled" if e.value else "Disabled"
            status.set_text(f"Status: {state}")
            ui.notify(f"{title}: {state}")

        with ui.row().classes("items-center justify-center gap-4"):
            ui.switch("Enable", value=True, on_change=toggle_camera)
            # lambda delays ui.notify() until the button is clicked.
            ui.button("Capture", on_click=lambda: ui.notify(f"{title}: Capture requested"))


def picture_card(title, image_path):
    """Static image preview card with disabled placeholder controls."""
    with ui.card().classes("items-center gap-2"):
        ui.label(title).classes("text-xl")
        ui.separator()

        ui.image(image_path).classes(
            "w-128 h-96"
        ).props("fit=contain")

        ui.separator()

        with ui.row().classes("w-full justify-between items-center"):
            ui.switch("Enable").disable()
            ui.button("Capture").disable()

STATUS_COLORS = {
    "ok": "#164B29",     # Green: normal
    "low": "#B58900",    # Amber: caution (auto-clears on refill)
    "empty": "#8A1830",  # Red: warning/shutdown (latched until reset)
    "fault": "#1E4E79",  # Blue: sensor out of range / lid open
}


def status_button(name, on_reset=None):
    """3-state status button: green (ok), amber (low), red (empty)."""
    # Each call creates its OWN private `current_state` inside the closure, so
    # multiple indicator buttons don't step on each other.
    current_state = "ok"

    def reset_status():
        # Ask the Pico to clear the latch; the button flips back to green once
        # the Pico confirms the new state (single source of truth).
        if on_reset is not None and current_state != "ok":
            on_reset()

    button = ui.button(
        name,
        color=STATUS_COLORS["ok"],
        on_click=reset_status,
    ).classes("w-40 h-20")

    if on_reset is None:
        button.disable()

    # Returned to the caller so main.py can update this button's color/state.
    def set_status(state):
        # `nonlocal` is needed because `current_state` is an immutable string
        # living in the outer status_button() scope (not global).
        nonlocal current_state
        # Accept bools too for backward compatibility (True -> "empty", False -> "ok").
        if isinstance(state, bool):
            state = "empty" if state else "ok"
        current_state = state if state in STATUS_COLORS else "ok"
        button.set_background_color(STATUS_COLORS[current_state])

    return set_status
