"""Reusable dialog for GUI display preferences."""

from nicegui import ui
from modules.camera_tools import discover_cameras
from modules.settings_store import (
    CAMERA_MODES,
    COUNTER_FEATURE_OPTIONS,
    DASHBOARD_OPTIONS,
    DEFAULT_SETTINGS,
    FEEDER_FEATURE_OPTIONS,
    TAB_OPTIONS,
    WARNING_OPTIONS,
    list_logo_files,
    load_settings,
    save_settings,
    list_placeholder_files,
)


def build_settings_dialog(
    filename,
    on_apply=None,
    apply_label="Save & Reload",
    on_hardware_save=None,
):
    """Return a function that opens the dialog with the latest saved settings."""
    # Maps each settings.json key -> its NiceGUI input/select/checkbox widget.
    fields = {}

    def logo_options(selected):
        options = {name: name for name in list_logo_files()}
        # Keep a saved selection visible if its asset was moved or removed
        # so opening the dialog doesn't silently blank out the dropdown.
        if selected not in options:
            options[selected] = f"{selected} (missing)"
        return options

    def camera_options(selected):
        # Dict unpacking (`**discover_cameras()`) merges the detected USB
        # cameras into this dropdown dictionary after the "Unassigned" option.
        options = {
            "": "Unassigned",
            **discover_cameras(),
        }

        if selected not in options:
            options[selected] = f"{selected} (unavailable)"

        return options

    def placeholder_options(selected):
        options = {
            name: name
            for name in list_placeholder_files()
        }

        if selected not in options:
            options[selected] = f"{selected} (missing)"

        return options

    # Refreshes dropdown lists AND values every time the dialog opens, so newly
    # plugged-in USB cameras or added images appear without restarting the app.
    def fill_fields(values):

        for key, widget in fields.items():

            if key == "logo_file":
                widget.set_options(
                    logo_options(values[key]),
                    value=values[key],
                )

            elif key.endswith("_device"):
                widget.set_options(
                    camera_options(values[key]),
                    value=values[key],
                )

            elif key.endswith("_placeholder"):
                widget.set_options(
                    placeholder_options(values[key]),
                    value=values[key],
                )

            else:
                widget.set_value(values[key])

    def open_dialog():
        try:
            values = load_settings(filename)
        except (OSError, ValueError) as error:
            ui.notify(
                f"Could not read settings: {error}. Showing defaults.",
                type="warning",
                multi_line=True,
            )
            values = DEFAULT_SETTINGS.copy()
        fill_fields(values)
        dialog.open()

    def save(apply=False):
        values = {}
        for key, widget in fields.items():
            default = DEFAULT_SETTINGS[key]
            raw = widget.value
            # Quasar ui.number() can return None when cleared or float for ints;
            # coerce safely so validate_settings()'s strict type check is happy.
            if type(default) is float:
                values[key] = default if raw is None else float(raw)
            elif type(default) is int:
                values[key] = default if raw is None else int(round(raw))
            else:
                values[key] = raw
        try:
            saved = save_settings(filename, values)
        except (OSError, ValueError) as error:
            ui.notify(f"Settings not saved: {error}", type="negative")
            return

        if on_hardware_save is not None:
            on_hardware_save(saved)

        dialog.close()
        ui.notify("Settings saved")
        if apply and on_apply is not None:
            on_apply()

    with ui.dialog() as dialog:
        with ui.card().classes("w-[600px] max-w-full max-h-[85vh] overflow-y-auto gap-3"):
            ui.label("Settings").classes("text-xl font-medium")
            fields["application_name"] = ui.input(
                "Application name", value=DEFAULT_SETTINGS["application_name"]
            ).classes("w-full").props("dense outlined")

            fields["logo_file"] = ui.select(
                logo_options(DEFAULT_SETTINGS["logo_file"]),
                label="Logo image",
                value=DEFAULT_SETTINGS["logo_file"],
            ).classes("w-full").props("dense outlined")
            ui.label(
                "Add logo images to assets/ (logo*.png, .jpg, .jpeg or .webp). "
                "Recommended width: 640 px or more; use a transparent PNG if desired."
            ).classes("text-xs text-grey")

            ui.separator()
            ui.label("Camera display").classes("font-medium")
            fields["camera_mode"] = ui.radio(
                CAMERA_MODES, value=DEFAULT_SETTINGS["camera_mode"]
            ).classes("w-full")

            with ui.grid(columns=2).classes("w-full gap-4"):
                # Builds identical controls for cam1 and cam2 using the key prefix.
                for slot in ("cam1", "cam2"):

                    name_key = f"{slot}_name"
                    device_key = f"{slot}_device"
                    image_key = f"{slot}_placeholder"

                    with ui.column().classes("w-full min-w-0 gap-2"):

                        fields[name_key] = ui.input(
                            "Camera name",
                            value=DEFAULT_SETTINGS[name_key],
                        ).classes("w-full").props("dense outlined")

                        fields[device_key] = ui.select(
                            camera_options(DEFAULT_SETTINGS[device_key]),
                            label="USB camera",
                            value=DEFAULT_SETTINGS[device_key],
                        ).classes("w-full").props("dense outlined")

                        fields[image_key] = ui.select(
                            placeholder_options(DEFAULT_SETTINGS[image_key]),
                            label="Placeholder image",
                            value=DEFAULT_SETTINGS[image_key],
                        ).classes("w-full").props("dense outlined")

            ui.separator()
            ui.label("Dashboard components").classes("font-medium")
            with ui.grid(columns=2).classes("w-full gap-1"):
                for key, label in DASHBOARD_OPTIONS.items():
                    fields[key] = ui.checkbox(label, value=DEFAULT_SETTINGS[key])

            # Individual warning toggles — automatically gray out when the master
            # "Warnings & Cautions" checkbox above is unchecked (same NiceGUI
            # data-binding trick used in slider_card.py!).
            ui.label("Individual warnings").classes("text-sm text-grey mt-1")
            with ui.grid(columns=2).classes("w-full gap-1 pl-4"):
                for key, label in WARNING_OPTIONS.items():
                    checkbox = ui.checkbox(label, value=DEFAULT_SETTINGS[key])
                    checkbox.bind_enabled_from(fields["show_status_indicators"], "value")
                    fields[key] = checkbox

            ui.separator()
            ui.label("Tab visibility").classes("font-medium")
            with ui.row().classes("w-full gap-4"):
                for key, label in TAB_OPTIONS.items():
                    fields[key] = ui.checkbox(label, value=DEFAULT_SETTINGS[key])

            ui.separator()
            ui.label("Counter Pico (V2)").classes("font-medium")
            ui.label(
                "Saves to counter_settings.json. Feature toggles auto-reboot the Pico; "
                "timings apply live (no reboot)."
            ).classes("text-xs text-grey")
            with ui.grid(columns=2).classes("w-full gap-1"):
                for key, label in COUNTER_FEATURE_OPTIONS.items():
                    fields[key] = ui.checkbox(label, value=DEFAULT_SETTINGS[key])
            with ui.grid(columns=2).classes("w-full gap-3 mt-1"):
                fields["counter_vib_pulse_ms"] = ui.number(
                    "Vibrator pulse (ms)",
                    value=DEFAULT_SETTINGS["counter_vib_pulse_ms"],
                    min=50, max=5000, step=50,
                ).classes("w-full").props("dense outlined")
                fields["counter_bind_s"] = ui.number(
                    "Binding timeout (s) — test: 4 / op: 10–15",
                    value=DEFAULT_SETTINGS["counter_bind_s"],
                    min=1, max=300, step=1,
                ).classes("w-full").props("dense outlined")
                fields["counter_primer_low_s"] = ui.number(
                    "Primer low (s) — test: 3 / op: 60–120",
                    value=DEFAULT_SETTINGS["counter_primer_low_s"],
                    min=1, max=600, step=1,
                ).classes("w-full").props("dense outlined")
                fields["counter_primer_empty_s"] = ui.number(
                    "Primer empty (s) — test: 6 / op: 120–240",
                    value=DEFAULT_SETTINGS["counter_primer_empty_s"],
                    min=2, max=1200, step=1,
                ).classes("w-full").props("dense outlined")

            ui.separator()
            ui.label("Feeder / Motor Control Pico").classes("font-medium")
            ui.label(
                "Saves to feeder_settings.json. Channel toggles auto-reboot the Pico "
                "(presets for Progressive vs. single-hopper APP); timings apply live."
            ).classes("text-xs text-grey")
            with ui.grid(columns=2).classes("w-full gap-1"):
                for key, label in FEEDER_FEATURE_OPTIONS.items():
                    fields[key] = ui.checkbox(label, value=DEFAULT_SETTINGS[key])
            with ui.grid(columns=2).classes("w-full gap-3 mt-1"):
                fields["feeder_low_s"] = ui.number(
                    "Feeder low (s) — test: 5 / op: 120",
                    value=DEFAULT_SETTINGS["feeder_low_s"],
                    min=1, max=600, step=1,
                ).classes("w-full").props("dense outlined")
                fields["feeder_empty_s"] = ui.number(
                    "Feeder empty (s) — test: 10 / op: 300",
                    value=DEFAULT_SETTINGS["feeder_empty_s"],
                    min=2, max=1200, step=1,
                ).classes("w-full").props("dense outlined")

            ui.separator()
            ui.label("Powder Level Pico").classes("font-medium")
            ui.label(
                "Saves to powder_settings.json on the Pico and applies immediately."
            ).classes("text-xs text-grey")
            with ui.grid(columns=2).classes("w-full gap-3"):
                fields["powder_empty_cm"] = ui.number(
                    "Empty distance (cm)",
                    value=DEFAULT_SETTINGS["powder_empty_cm"],
                    min=1.0, max=200.0, step=0.5, format="%.1f",
                ).classes("w-full").props("dense outlined")
                fields["powder_full_cm"] = ui.number(
                    "Full distance (cm)",
                    value=DEFAULT_SETTINGS["powder_full_cm"],
                    min=0.5, max=200.0, step=0.5, format="%.1f",
                ).classes("w-full").props("dense outlined")
                fields["powder_max_valid_cm"] = ui.number(
                    "Max valid distance (cm)",
                    value=DEFAULT_SETTINGS["powder_max_valid_cm"],
                    min=1.0, max=400.0, step=1.0, format="%.1f",
                ).classes("w-full").props("dense outlined")
                fields["powder_yellow_pct"] = ui.number(
                    "Yellow caution (%)",
                    value=DEFAULT_SETTINGS["powder_yellow_pct"],
                    min=1, max=100, step=1,
                ).classes("w-full").props("dense outlined")
                fields["powder_red_pct"] = ui.number(
                    "Red warning (%)",
                    value=DEFAULT_SETTINGS["powder_red_pct"],
                    min=0, max=99, step=1,
                ).classes("w-full").props("dense outlined")
                fields["powder_red_alarm_s"] = ui.number(
                    "Red alarm delay (s) — test: 3 / op: 10–30",
                    value=DEFAULT_SETTINGS["powder_red_alarm_s"],
                    min=1, max=300, step=1,
                ).classes("w-full").props("dense outlined")

            ui.separator()
            with ui.row().classes("w-full items-center justify-end gap-2"):
                # `lambda:` wrappers do two jobs here:
                #   1. Prevent running the function while building the dialog.
                #   2. Ignore the click event object NiceGUI passes to on_click,
                #      so `save()` uses apply=False instead of receiving an event!
                ui.button("Restore defaults", on_click=lambda: fill_fields(DEFAULT_SETTINGS)).props("flat")
                ui.button("Cancel", on_click=dialog.close).props("flat")
                ui.button("Save", on_click=lambda: save())
                if on_apply is not None:
                    ui.button(apply_label, on_click=lambda: save(apply=True))

    return open_dialog
