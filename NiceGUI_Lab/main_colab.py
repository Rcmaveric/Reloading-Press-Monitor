from nicegui import ui, app
from modules.dashboard import build_dashboard
from modules.theme import apply_theme
from modules.image_panel import build_image_panel
from modules.menu_bar import build_menu_bar
from modules.inventory_form import build_inventory_form
import os
import sys
from modules.csv_editor import build_csv_editor

restart_requested = False


def restart_application():
    global restart_requested
    restart_requested = True
    app.shutdown()

counter_state = {"count": 0}

@ui.page("/")
def main_page():
    apply_theme()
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
        spares_tab = ui.tab("Spares Log")
        inventory_tab = ui.tab("Inventory Log")

    with ui.tab_panels(
        tabs, value=dashboard_tab
    ).classes("w-full"):

        with ui.tab_panel(dashboard_tab).classes("p-0"):
            build_image_panel()
            
            set_counter_display = build_dashboard(
                counter_state,
                on_reset=reset_counter,
                on_increment=increment_counter,
            )

            reload_catalog, set_form_field = build_inventory_form(
                target_csv="data/inventory.csv",
                catalog_csv="data/spares.csv",
                title="New Entry",
                on_saved=lambda: reload_inventory()
            )

        with ui.tab_panel(spares_tab):
            build_csv_editor(
                "data/spares.csv",
                "Spares:",
                on_saved=reload_catalog
            )

        with ui.tab_panel(inventory_tab):
            reload_inventory = build_csv_editor(
                "data/inventory.csv",
                "Inventory:"
            )

if __name__ == "__main__":
    ui.run(
        title="My Program",
        #For private wifi external view
        host="0.0.0.0",
        #For public wifi and/or internal viewing only
        #host="127.0.0.1",
        port=8081,
        reload=False,
        show=False
    )
    if restart_requested:
        os.execv(sys.executable, [sys.executable, *sys.argv])