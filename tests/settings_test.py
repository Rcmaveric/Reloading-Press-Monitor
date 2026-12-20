# Run from NiceGUI_Lab:
#   python3 -m tests.settings_test
# This test changes local UI preferences only, not hardware or inventory files.

from pathlib import Path
from nicegui import ui
from modules.settings_panel import build_settings_dialog
from modules.settings_store import (
    DASHBOARD_OPTIONS, DEFAULT_SETTINGS, load_settings, resolve_logo_file,
)
from modules.theme import apply_theme


SETTINGS_FILE = Path("data/settings_test.json")


@ui.page("/")
def main_page():
    apply_theme()
    try:
        settings = load_settings(SETTINGS_FILE)
    except (OSError, ValueError) as error:
        ui.notify(f"Could not read settings: {error}. Showing defaults.",
                  type="warning", multi_line=True)
        settings = DEFAULT_SETTINGS.copy()

    open_settings = build_settings_dialog(
        SETTINGS_FILE, on_apply=ui.navigate.reload
    )
    with ui.row().classes("w-full items-center gap-1"):
        with ui.button("File", color=None).props("flat no-caps dense").classes("text-white"):
            with ui.menu():
                ui.menu_item("Settings", on_click=open_settings)

    ui.label("Settings test — display preferences only").classes("text-sm")
    with ui.tabs().classes("w-full") as tabs:
        dashboard = ui.tab("Dashboard")
        spares = ui.tab("Spare Parts") if settings["show_spares_tab"] else None
        inventory = ui.tab("Inventory") if settings["show_inventory_tab"] else None

    with ui.tab_panels(tabs, value=dashboard).classes("w-full"):
        with ui.tab_panel(dashboard):
            ui.label(settings["application_name"]).classes("text-2xl")

            # Disabled mode creates no camera preview at all.
            if settings["camera_mode"] == "placeholder":
                with ui.row().classes("w-full justify-center gap-4"):
                    for name, image in [("Camera 1", "assets/sample1.jpg"),
                                        ("Camera 2", "assets/sample2.png")]:
                        with ui.card().classes("w-56 items-center"):
                            ui.label(name)
                            ui.image(image).classes("w-full h-36").props("fit=contain")
            elif settings["camera_mode"] == "enabled":
                ui.label("Live camera display unavailable in this test.").classes("text-sm")

            # Simple visual stand-ins demonstrate conditional rendering.
            with ui.row().classes("w-full justify-center gap-3"):
                for key, label in DASHBOARD_OPTIONS.items():
                    if not settings[key]:
                        continue
                    if key == "show_logo":
                        with ui.card().classes("items-center justify-center max-w-full"):
                            logo_path = resolve_logo_file(settings["logo_file"])
                            if logo_path is None:
                                ui.label("Logo image unavailable")
                            else:
                                ui.image(str(logo_path)).classes(
                                    "w-80 max-w-full"
                                ).props("fit=contain")
                    else:
                        with ui.card().classes("w-40 h-20 items-center justify-center"):
                            ui.label(label)

        if spares is not None:
            with ui.tab_panel(spares):
                ui.label("Spare Parts — tab visibility preview")

        if inventory is not None:
            with ui.tab_panel(inventory):
                ui.label("Inventory — tab visibility preview")


if __name__ == "__main__":
    ui.run(
        title="Settings Test",
        host="127.0.0.1",
        port=8087,
        reload=False,
        show=False,
    )
