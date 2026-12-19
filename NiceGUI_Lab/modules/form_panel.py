from nicegui import ui


def build_form_panel():

    with ui.card().classes("w-full gap-2"):

        with ui.row().classes(
            "w-full items-center justify-center gap-2 flex-nowrap"
        ):
            for name in [
                "Date",
                "Cartridge",
                "Caliber",
                "Bullet",
                "Bullet Type",
                "Charge",
                "Powder",
                "Powder Volume",
                "Case",
                "Case Brand",
                "Case Length",
                "COAL",
                "Primer"
            ]:
                ui.input(name).props("dense outlined").classes("flex-1 min-w-0")

        ui.separator()

        with ui.row().classes(
            "w-full items-center justify-center gap-4"
        ):
            ui.button("Clear").disable()

            ui.select(
                [],
                label="Select Preset"
            ).classes("w-96").props("dense outlined")

            ui.button("Copy").disable()
            ui.button("Save").disable()