from nicegui import ui
from modules.status_panel import build_status_panel

ui.dark_mode().enable()

setters = build_status_panel({
    "Indicator 1": lambda: ui.notify("Indicator 1 acknowledged"),
    "Indicator 2": lambda: ui.notify("Indicator 2 acknowledged"),
    "Indicator 3": None,
})

ui.separator()

with ui.row().classes("justify-center gap-4"):
    for name in setters:
        ui.switch(
            name,
            on_change=lambda e, name=name: setters[name](e.value)
        )

ui.run(
        title="Status Test:",
        #For private wifi external view
        host="0.0.0.0",
        #For public wifi and/or internal viewing only
        #host="127.0.0.1",
        port=8085,
        reload=False,
        show=False
    )