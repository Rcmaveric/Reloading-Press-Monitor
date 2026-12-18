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
        ui.button("Reset", on_click=on_reset).classes("w-full")

    def set_value(new_value):
        value_label.set_text(f"{int(new_value):04d}")

    return set_value

def display_card(title, value, width="w-48", text_size="text-3xl"):
    with ui.card().classes(f"{width} items-center justify-center"):
        ui.label(title)
        ui.label(value).classes(text_size)


def progress_card(title, value, width="w-48", text_size="text-3xl"):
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
    with ui.card().classes(f"{width} items-center justify-start gap-3 p-3"):
        ui.label(title).classes("text-lg font-medium")

        ui.image(image_path).classes(image_classes)

        status = ui.label("Status: Enabled").classes("text-sm")

        def toggle_camera(e):
            state = "Enabled" if e.value else "Disabled"
            status.set_text(f"Status: {state}")
            ui.notify(f"{title}: {state}")

        with ui.row().classes("items-center justify-center gap-4"):
            ui.switch("Enable", value=True, on_change=toggle_camera)
            ui.button("Capture", on_click=lambda: ui.notify(f"{title}: Capture requested"))

def picture_card(title, image_path):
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

    signal_active = False
    latched = False

    def reset_status():
        nonlocal latched

        if not signal_active and latched:
            latched = False
            button.set_background_color("#164B29")

            if on_reset is not None:
                on_reset()

    button = ui.button(
        name,
        color="#164B29",
        on_click=reset_status
    ).classes("w-40 h-20")

    if on_reset is None:
        button.disable()

    def set_status(active):
        nonlocal signal_active, latched

        signal_active = active

        if signal_active:
            latched = True
            button.set_background_color("#8A1830")

    return set_status