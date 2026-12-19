from nicegui import ui
from modules.widgets import picture_card
from modules.slider_card import build_slider_card
from modules.settings_store import DEFAULT_SETTINGS


def build_image_panel(settings=None):
    # Existing callers can omit settings and retain both sample images and sliders.
    settings = DEFAULT_SETTINGS if settings is None else settings
    camera_mode = settings["camera_mode"]
    show_sliders = settings["show_sliders"]

    if camera_mode == "disabled" and not show_sliders:
        return

    with ui.row().classes("w-full justify-center items-stretch gap-8"):
        if show_sliders:
            build_slider_card("Channel 1")

        if camera_mode == "placeholder":
            picture_card("Potato Cam", "assets/sample1.jpg")
            picture_card("Endoscope Cam", "assets/sample2.png")
        elif camera_mode == "enabled":
            # Live display is not implemented; do not open camera devices.
            with ui.card().classes("items-center justify-center"):
                ui.label("Live camera display is not implemented yet.")

        if show_sliders:
            build_slider_card("Channel 2", value=25)
