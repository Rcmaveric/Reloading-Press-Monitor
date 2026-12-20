# Launch from the NiceGUI_Lab directory:
#   python3 -m tests.spreadsheet_test
# -m runs this test as a module; keep NiceGUI_Lab as the working directory
# so modules/ imports and relative asset/data paths work.

from nicegui import ui, app
from modules.csv_editor import build_csv_editor
from modules.inventory_form import build_inventory_form
from modules.menu_bar import build_menu_bar
from modules.form_panel import build_form_panel
from modules.widgets import counter_card
import os
import sys

restart_requested = False

def restart_application():
    global restart_requested
    restart_requested = True
    print("Restart requested:", restart_requested, flush=True)
    app.shutdown()

counter_state = {"count": 0}

@ui.page("/")
def main_page():
    ui.dark_mode().enable()

    build_menu_bar(restart_application)

    def sync_counter():
        set_counter_display(counter_state["count"])
        set_form_field("Quantity", counter_state["count"])

    def reset_counter():
        counter_state["count"] = 0
        sync_counter()

    def increment_counter():
        counter_state["count"] += 1
        sync_counter()

    with ui.tabs().classes("w-full") as tabs:
        dashboard_tab = ui.tab("Dashboard")
        inventory = ui.tab("Inventory")
        spares = ui.tab("Spare Parts")

    with ui.tab_panels(tabs, value=dashboard_tab).classes("w-full"):

        with ui.tab_panel(dashboard_tab).classes("p-0"):
            with ui.row().classes("items-center gap-4"):
                set_counter_display = counter_card(
                    "Counter",
                    f'{counter_state["count"]:04d}',
                    width="w-72",
                    on_reset=reset_counter,
                )
                # Temporary button to simulate a microcontroller press
                ui.button("+1 Test Press", on_click=increment_counter)

            reload_catalog, set_form_field = build_inventory_form(
                on_saved=lambda: reload_inventory()
            )

        with ui.tab_panel(inventory):
            reload_inventory = build_csv_editor(
                "data/inventory.csv",
                "Component Inventory"
            )

        with ui.tab_panel(spares):
            build_csv_editor(
                "data/spares.csv",
                "Spare Parts Inventory",
                on_saved=reload_catalog
            )
    
if __name__ == "__main__":
    ui.run(
        #For private wifi external view
        host="0.0.0.0",
        #For public wifi and/or internal viewing only
        #host="127.0.0.1",
        port=8084,
        reload=False,
        show=False
    )

    print("Server stopped:", restart_requested, flush=True)

    if restart_requested:
        print("Restarting Python...", flush=True)
        # Preserve the original -m invocation when restarting (Python 3.10+).
        os.execv(sys.executable, [sys.executable, *sys.orig_argv[1:]])