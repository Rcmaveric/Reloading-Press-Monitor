from nicegui import app, ui

def build_menu_bar(restart_action, settings_action=None, about_description=None):
    # About window
    with ui.dialog() as about:
        with ui.card():
            ui.label("Gipsy Industries").classes("text-2xl")
            ui.label(about_description or "NiceGUI AMMO Plant Development Lab")
            ui.label("Brought to you by RCMaveric and his side kick Gipsy")
            ui.label("Hardware-independent demonstration 14 Dec 2026")
            ui.button("Close", on_click=about.close)

    with ui.dialog() as shutdown:
        with ui.card():
            ui.label("Exit Application").classes("text-xl")
            ui.label("Are you sure you want to exit?")

            with ui.row():
                ui.button("Cancel", on_click=shutdown.close)
                ui.button("Exit", on_click=app.shutdown)

    with ui.dialog() as restart:
        with ui.card():
            ui.label("Restart Application").classes("text-xl")
            ui.label("Are you sure you want to restart?")

            with ui.row():
                ui.button("Cancel", on_click=restart.close)
                ui.button("Restart", on_click=restart_action)

    # Menu bar
    with ui.column().classes("w-full gap-0"):
        with ui.row().classes("w-full items-center gap-1 p-0"):
            with ui.button("File", color=None).props(
                "flat no-caps dense"
            ).classes("text-white"):
                with ui.menu():
                    if settings_action is not None:
                        ui.menu_item("Settings", on_click=settings_action)
                        ui.separator()
                    ui.menu_item("Restart", on_click=restart.open)
                    ui.separator()
                    ui.menu_item("Exit", on_click=shutdown.open)

            with ui.button("Help", color=None).props(
                "flat no-caps dense"
            ).classes("text-white"):
                with ui.menu():
                    ui.menu_item("About", on_click=about.open)

        ui.separator()