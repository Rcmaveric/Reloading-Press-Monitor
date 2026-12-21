from pathlib import Path
from nicegui import ui


def camera_display_card(
    title,
    slot_id,
    mode="live",
    placeholder=None,
    device="",
):

    if mode == "disabled":
        return

    if mode == "placeholder":

        with ui.card().classes("w-[600px] items-center"):

            ui.label(title).classes("text-xl")

            if placeholder and Path(placeholder).is_file():
                ui.image(str(placeholder)).classes("w-full")
            else:
                ui.label("No placeholder image")

    elif mode == "live":

        from modules.camera_preview_card import camera_preview_card

        camera_preview_card(
            title=title,
            slot_id=slot_id,
            device=device,
        )