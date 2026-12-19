from nicegui import ui
from modules.widgets import status_button


def build_status_panel(indicators, title="Warnings & Cautions"):

    setters = {}

    with ui.card().classes("w-full items-center gap-2"):
        ui.label(title)

        with ui.row().classes("justify-center gap-2"):
            for name, on_reset in indicators.items():
                setters[name] = status_button(
                    name,
                    on_reset=on_reset
                )

    return setters