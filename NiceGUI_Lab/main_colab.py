from nicegui import ui, app
from modules.dashboard import build_dashboard
from modules.theme import apply_theme
from modules.image_panel import build_image_panel
from modules.menu_bar import build_menu_bar
from modules.inventory_form import build_inventory_form
from modules.csv_editor import build_csv_editor
from modules.settings_panel import build_settings_dialog
from modules.settings_store import DEFAULT_SETTINGS, load_settings
from pathlib import Path
import os
import sys

SETTINGS_FILE = Path("data/settings_colab.json")
restart_requested = False


def restart_application():
    global restart_requested
    restart_requested = True
    app.shutdown()


counter_state = {"count": 0}


@ui.page("/")
def main_page():
    apply_theme()

    # Read the shared local preferences each time a browser loads the page.
    try:
        settings = load_settings(SETTINGS_FILE)
    except (OSError, ValueError) as error:
        ui.notify(f"Could not read settings: {error}. Showing defaults.",
                  type="warning", multi_line=True)
        settings = DEFAULT_SETTINGS.copy()

    ui.page_title(settings["application_name"])
    open_settings = build_settings_dialog(
        SETTINGS_FILE, on_apply=ui.navigate.reload
    )
    build_menu_bar(
        restart_application,
        settings_action=open_settings,
        about_description="NiceGUI Electronics Inventory Lab",
    )

    # Optional widgets may not exist. Guard callbacks so hidden components
    # do not raise errors or prevent inventory records from being saved.
    set_counter_display = None
    set_form_field = None
    reload_inventory = None
    reload_catalog = None

    def sync_counter():
        if set_counter_display is not None:
            set_counter_display(counter_state["count"])
        if set_form_field is not None:
            set_form_field("Quantity", counter_state["count"])

    def reset_counter():
        counter_state["count"] = 0
        sync_counter()

    def increment_counter():
        counter_state["count"] += 1
        sync_counter()

    def refresh_inventory():
        if reload_inventory is not None:
            reload_inventory()

    with ui.tabs().classes("w-full") as tabs:
        dashboard_tab = ui.tab("Dashboard")
        spares_tab = ui.tab("Spares Log") if settings["show_spares_tab"] else None
        inventory_tab = ui.tab("Inventory Log") if settings["show_inventory_tab"] else None

    with ui.tab_panels(tabs, value=dashboard_tab).classes("w-full"):

        with ui.tab_panel(dashboard_tab).classes("p-0"):
            build_image_panel(settings=settings)

            set_counter_display = build_dashboard(
                counter_state,
                on_reset=reset_counter,
                on_increment=increment_counter,
                settings=settings,
            )

            if settings["show_input_form"]:
                reload_catalog, set_form_field = build_inventory_form(
                    target_csv="data/inventory.csv",
                    catalog_csv="data/spares.csv",
                    title="New Entry",
                    on_saved=refresh_inventory,
                )

        if spares_tab is not None:
            with ui.tab_panel(spares_tab):
                build_csv_editor(
                    "data/spares.csv",
                    "Spares:",
                    on_saved=reload_catalog,
                )

        if inventory_tab is not None:
            with ui.tab_panel(inventory_tab):
                reload_inventory = build_csv_editor(
                    "data/inventory.csv",
                    "Inventory:",
                )


if __name__ == "__main__":
    ui.run(
        title="My Program",
        # For private wifi external view
        host="0.0.0.0",
        # For public wifi and/or internal viewing only
        # host="127.0.0.1",
        port=8081,
        reload=False,
        show=False,
    )
    if restart_requested:
        os.execv(sys.executable, [sys.executable, *sys.argv])
