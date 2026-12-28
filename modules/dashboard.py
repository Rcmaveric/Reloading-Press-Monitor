"""Builds the center dashboard row (counter, logo, status panel, level gauge)."""

from nicegui import ui
from modules.widgets import counter_card, logo_card, progress_card
from modules.status_panel import build_status_panel
from modules.settings_store import DEFAULT_SETTINGS, WARNING_OPTIONS, resolve_logo_file


def build_dashboard(counter_state, on_reset=None, on_increment=None, settings=None, on_warning_reset=None, on_buzz_primer=None, on_buzz_powder=None ):
    # Existing callers can omit settings and keep the original layout.
    # (Accepting None and falling back inside the function avoids using a
    # shared dict directly as a default argument.)
    settings = DEFAULT_SETTINGS if settings is None else settings
    ui.label(settings["application_name"]).classes("text-2xl")
    ui.separator()

    # Only show the Warnings & Cautions card if the master switch is on AND at
    # least one individual warning is enabled (avoids drawing an empty card).
    enabled_warnings = (
        {
            # `label=label` freezes each iteration's text inside the lambda —
            # without it, every button would use the LAST label in the loop!
            label: (
                lambda label=label: on_warning_reset(label)
                if on_warning_reset is not None
                else ui.notify(f"{label} acknowledged")
            )
            for key, label in WARNING_OPTIONS.items()
            if settings[key]
        }
        if settings["show_status_indicators"]
        else {}
    )
    # Holds {label: set_status} returned by build_status_panel() so main.py
    # can update each indicator's color ("ok" / "low" / "empty" / "fault").
    warning_setters = {}
    set_counter_display = None
    set_level_display = None
    # Skip creating an empty row if every dashboard component is toggled off.
    # `any(...)` stops as soon as it finds the first True setting.
    if not (
        settings["show_counter"]
        or settings["show_logo"]
        or enabled_warnings
        or settings["show_level"]
    ):
        return set_counter_display, warning_setters, set_level_display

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
                on_buzz_primer=on_buzz_primer,
                on_buzz_powder=on_buzz_powder,
            )

            # Temporary button to simulate a count event (uses the passed-in on_increment).
            # ui.button("+1 Test Count", on_click=on_increment)

        if settings["show_logo"] or enabled_warnings:
            with ui.column().classes("w-[900px] items-stretch gap-2"):
                if settings["show_logo"]:
                    logo_path = resolve_logo_file(settings["logo_file"])
                    if logo_path is not None:
                        logo_card(str(logo_path), width="w-full", size="w-full max-w-[600px] max-h-44")
                    else:
                        with ui.card().classes("w-full items-center"):
                            ui.label("Logo image unavailable")

                if enabled_warnings:
                    warning_setters = build_status_panel(enabled_warnings)

        if settings["show_level"]:
            set_level_display = progress_card("Powder Level", 0.0, width="w-72")

    # Returns (counter setter or None, {warning_label: set_status}, level setter or None).
    return set_counter_display, warning_setters, set_level_display