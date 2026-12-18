from nicegui import ui
from datetime import date

with ui.input("Date", value=date.today().isoformat()) as date_field:

    with ui.menu() as calendar_menu:
        ui.date().bind_value(date_field)

    with date_field.add_slot("append"):
        ui.icon("event").on("click", calendar_menu.open).classes(
            "cursor-pointer"
        )

ui.run(
    host="127.0.0.1",
    port=8083,
    reload=False,
    show=False
)