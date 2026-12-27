"""Reusable top menu bar with About, Settings, Restart, and Exit dialogs."""

from nicegui import app, ui


def build_menu_bar(restart_action, settings_action=None, about_description=None):
    # NiceGUI dialogs are built up front (hidden) and shown later by calling
    # `dialog.open`. Passing `about.open` without `()` hands over the callback.
    # About window
    with ui.dialog() as about:
        with ui.card().classes("max-w-md gap-2"):
            ui.label("Reloading Press Monitor").classes("text-2xl font-medium")
            # `or` fallback: uses the default text if about_description is None or "".
            ui.label(about_description or "NiceGUI Press Monitor & Pico Controller Suite")
            ui.label(
                "Live dual cameras, modular Counter/Primer/Binding monitor, "
                "dual-channel Feeder Motor Controller, Powder Level gauge, and CSV logging."
            ).classes("text-sm text-grey")
            ui.label(
                "Safety note: Operator-assistance tool only — never leave a press unattended."
            ).classes("text-xs text-warning")
            ui.separator()
            ui.label("Built by RCMaveric & Gipsy Industries").classes("text-xs text-grey")
            ui.button("Close", on_click=about.close)

    with ui.dialog() as shutdown:
        with ui.card():
            ui.label("Exit Application").classes("text-xl")
            ui.label("Are you sure you want to exit?")

            with ui.row():
                ui.button("Cancel", on_click=shutdown.close)
                # No parentheses — only shuts down the server when clicked.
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
                    # Hide the Settings item when no settings_action callback was provided.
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
