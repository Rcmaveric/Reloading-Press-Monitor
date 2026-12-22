"""Reusable row of latching Warning/Caution indicator buttons."""

from nicegui import ui
from modules.widgets import status_button


def build_status_panel(indicators, title="Warnings & Cautions"):
    """Build one latching status button per entry in {label: on_reset_callback}.

    Returns a dict of {label: set_status_function} so calling code can turn
    any indicator on or off by name (e.g. setters["Indicator 1"](True)).
    """
    setters = {}

    with ui.card().classes("w-full items-center gap-2"):
        ui.label(title)

        with ui.row().classes("justify-center gap-2"):
            for name, on_reset in indicators.items():
                # status_button() returns a setter function with its own private
                # latched/signal memory, stored here under the indicator's name.
                setters[name] = status_button(
                    name,
                    on_reset=on_reset,
                )

    return setters
