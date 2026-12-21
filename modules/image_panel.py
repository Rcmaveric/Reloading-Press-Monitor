from pathlib import Path
from nicegui import ui
from modules.slider_card import build_slider_card
from modules.settings_store import (
    DEFAULT_SETTINGS,
    list_placeholder_files,
)
from modules.camera_display_card import camera_display_card


def build_image_panel(settings=None):

    settings = DEFAULT_SETTINGS if settings is None else settings
    camera_mode = settings["camera_mode"]
    show_sliders = settings["show_sliders"]

    if camera_mode == "disabled" and not show_sliders:
        return

    available_images = list_placeholder_files()

    with ui.row().classes(
        "w-full justify-center items-stretch gap-8"
    ):

        if show_sliders:
            build_slider_card("Channel 1")

        if camera_mode != "disabled":

            for slot in ("cam1", "cam2"):

                filename = settings[f"{slot}_placeholder"]

                placeholder = (
                    Path("assets") / filename
                    if filename in available_images
                    else None
                )

                camera_display_card(
                    title=settings[f"{slot}_name"],
                    slot_id=slot,
                    mode=(
                        "live" if camera_mode == "enabled"
                        else "placeholder"
                    ),
                    placeholder=placeholder,
                    device=settings[f"{slot}_device"],
                )

        if show_sliders:
            build_slider_card("Channel 2", value=25)