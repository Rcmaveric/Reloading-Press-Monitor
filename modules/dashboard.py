"""Builds the center dashboard row (counter, logo, status panel, level gauge)."""

from nicegui import ui
from modules.widgets import counter_card, logo_card, progress_card
from modules.status_panel import build_status_panel
from modules.settings_store import DEFAULT_SETTINGS, resolve_logo_file


def build_dashboard(counter_state, on_reset=None, on_increment=None, settings=None):
    # Existing callers can omit settings and keep the original layout.
    # (Accepting None and falling back inside the function avoids using a
    # shared dict directly as a default argument.)
    settings = DEFAULT_SETTINGS if settings is None else settings
    ui.label(settings["application_name"]).classes("text-2xl")
    ui.separator()

    set_counter_display = None
    # Skip creating an empty row if every dashboard component is toggled off.
    # `any(...)` stops as soon as it finds the first True setting.
    if not any(settings[key] for key in (
        "show_counter", "show_logo", "show_status_indicators", "show_level"
    )):
        return set_counter_display

    with ui.row().classes("w-full justify-center items-stretch gap-4"):
        if settings["show_counter"]:
            # f'{value:04d}' pads the integer with leading zeros (e.g. 7 -> "0007").
            # counter_card() returns a setter function so main.py can update the
            # label text later without needing direct access to the widget.
            set_counter_display = counter_card(
                "Counter",
                f'{counter_state["count"]:04d}',
                width="w-72",
                on_reset=on_reset,
            )

            # Temporary button to simulate a count event (uses the passed-in on_increment).
            # ui.button("+1 Test Count", on_click=on_increment)

        if settings["show_logo"] or settings["show_status_indicators"]:
            with ui.column().classes("w-[900px] items-stretch gap-2"):
                if settings["show_logo"]:
                    logo_path = resolve_logo_file(settings["logo_file"])
                    if logo_path is not None:
                        logo_card(str(logo_path), width="w-full", size="w-80")
                    else:
                        with ui.card().classes("w-full items-center"):
                            ui.label("Logo image unavailable")

                if settings["show_status_indicators"]:
                    # Each value is a `lambda` (a tiny unnamed function) so
                    # ui.notify() waits until that indicator is clicked instead
                    # of firing immediately while building the page.
                    build_status_panel({
                        "Indicator 1": lambda: ui.notify("Indicator 1 acknowledged"),
                        "Indicator 2": lambda: ui.notify("Indicator 2 acknowledged"),
                        "Indicator 3": lambda: ui.notify("Indicator 3 acknowledged"),
                        "Indicator 4": lambda: ui.notify("Indicator 4 acknowledged"),
                        "Indicator 5": lambda: ui.notify("Indicator 5 acknowledged"),
                    })

        if settings["show_level"]:
            progress_card("Volume Level", 0.5, width="w-72")

    # Returned as a callback (or None if show_counter is False).
    return set_counter_display
