"""Top panel row combining optional feeder slider cards and two camera cards."""

from nicegui import ui
from modules.slider_card import build_slider_card
from modules.settings_store import (
    ASSETS_DIR,
    DEFAULT_SETTINGS,
    list_placeholder_files,
)
from modules.camera_display_card import camera_display_card


def build_image_panel(
    settings=None,
    on_case_speed=None,
    on_case_auto=None,
    on_case_feed=None,
    on_bullet_speed=None,
    on_bullet_auto=None,
    on_bullet_feed=None,
):
    # Holds the returned (set_speed, set_auto) "remote control" tuples for each
    # feeder card so main.py can sync them when physical Pico buttons change.
    slider_controls = {}

    # Existing callers can omit settings and fall back to defaults.
    settings = DEFAULT_SETTINGS if settings is None else settings
    camera_mode = settings["camera_mode"]
    show_sliders = settings["show_sliders"]
    show_case = show_sliders and settings.get("feeder_use_case", True)
    show_bullet = show_sliders and settings.get("feeder_use_bullet", True)

    # Don't render an empty spacer row when both cameras and sliders are hidden.
    # Returning the empty dict keeps callers safe (no None-check crash).
    if camera_mode == "disabled" and not (show_case or show_bullet):
        return slider_controls

    available_images = list_placeholder_files()

    with ui.row().classes(
        "w-full justify-center items-stretch gap-8"
    ):

        if show_case:
            # Left card: Case Feeder. Stores (set_speed, set_auto) under "case".
            slider_controls["case"] = build_slider_card(
                "Case Feeder",
                on_speed_change=on_case_speed,
                on_auto_change=on_case_auto,
                on_feed_change=on_case_feed,
            )

        if camera_mode != "disabled":
            # Both slots share the same settings naming pattern:
            # cam1_name / cam1_device / cam1_placeholder (and cam2_*).
            for slot in ("cam1", "cam2"):

                filename = settings[f"{slot}_placeholder"]

                # Use ASSETS_DIR (anchored to the project root) so placeholder
                # images load no matter which folder you launch main.py from.
                placeholder = (
                    ASSETS_DIR / filename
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

        if show_bullet:
            # Right card: Bullet Feeder. No hardcoded starting value so the
            # card syncs directly from the Pico's saved speed on connect.
            slider_controls["bullet"] = build_slider_card(
                "Bullet Feeder",
                on_speed_change=on_bullet_speed,
                on_auto_change=on_bullet_auto,
                on_feed_change=on_bullet_feed,
            )
    return slider_controls