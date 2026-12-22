"""Reusable NiceGUI card widgets (counter, display, progress, logo, status)."""

from nicegui import ui


def counter_card(
    title,
    value="0000",
    width="w-48",
    text_size="text-5xl",
    on_reset=None,
):
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.label(title)
        value_label = ui.label(value).classes(text_size)
        ui.separator()
        # on_reset is passed without () so it only runs when Reset is clicked.
        ui.button("Reset", on_click=on_reset).classes("w-full")

    # CLOSURE PATTERN: This inner function "remembers" `value_label` even after
    # counter_card() finishes returning. The caller gets back `set_value` and
    # can update the screen number without knowing how the card is built.
    def set_value(new_value):
        value_label.set_text(f"{int(new_value):04d}")

    return set_value


def display_card(title, value, width="w-48", text_size="text-3xl"):
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.label(title)
        ui.label(value).classes(text_size)


def progress_card(title, value, width="w-48", text_size="text-3xl"):
    # `value` is expected between 0.0 and 1.0 (e.g. 0.5 displays as "50%").
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.label(title)
        ui.label(f"{value:.0%}").classes(text_size)
        ui.linear_progress(value=value, show_value=False, size="12px")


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


def status_button(name, on_reset=None):
    """Latching warning button: stays red even after the fault clears until reset."""
    # Each call to status_button() creates its OWN private copy of these two
    # variables inside the closure, so multiple buttons don't affect each other.
    signal_active = False
    latched = False

    def reset_status():
        # `nonlocal` is needed because `latched` is an immutable bool living in
        # the outer status_button() function (not at module/global scope).
        # Compare with main.py's dict "box" trick, which avoids `nonlocal`.
        nonlocal latched

        # Only allow clearing the alarm once the underlying signal is gone.
        if not signal_active and latched:
            latched = False
            button.set_background_color("#164B29")

            if on_reset is not None:
                on_reset()

    button = ui.button(
        name,
        color="#164B29",
        on_click=reset_status,
    ).classes("w-40 h-20")

    if on_reset is None:
        button.disable()

    # Returned to the caller so sensor/alarm code can call set_status(True/False).
    def set_status(active):
        nonlocal signal_active, latched

        signal_active = active

        if signal_active:
            latched = True
            button.set_background_color("#8A1830")

    return set_status
