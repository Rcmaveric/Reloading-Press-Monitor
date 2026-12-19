"""Validated JSON storage for local GUI presentation preferences."""

import json
from pathlib import Path


DEFAULT_SETTINGS = {
    "application_name": "Gipsy Industries: Computer",
    "camera_mode": "placeholder",
    "show_sliders": True,
    "show_counter": True,
    "show_logo": True,
    "show_status_indicators": True,
    "show_level": True,
    "show_input_form": True,
    "show_spares_tab": True,
    "show_inventory_tab": True,
}

CAMERA_MODES = {
    "disabled": "Disabled — omit the camera panel",
    "placeholder": "Placeholders — show sample images",
    "enabled": "Enabled — request live display",
}

DASHBOARD_OPTIONS = {
    "show_sliders": "Sliders",
    "show_counter": "Counter",
    "show_logo": "Logo",
    "show_status_indicators": "Warnings & Cautions",
    "show_level": "Level display",
    "show_input_form": "Input form",
}

TAB_OPTIONS = {
    "show_spares_tab": "Spare Parts",
    "show_inventory_tab": "Inventory",
}


def validate_settings(values):
    """Fill missing preferences with defaults; reject invalid known values."""
    if not isinstance(values, dict):
        raise ValueError("Settings must be a JSON object")

    settings = DEFAULT_SETTINGS.copy()
    for key, default in DEFAULT_SETTINGS.items():
        if key in values:
            value = values[key]
            if type(value) is not type(default):
                raise ValueError(f"Invalid value for {key}")
            settings[key] = value

    settings["application_name"] = settings["application_name"].strip()
    if not settings["application_name"]:
        raise ValueError("Application name cannot be empty")
    if settings["camera_mode"] not in CAMERA_MODES:
        raise ValueError("Invalid camera display mode")

    return settings


def load_settings(filename):
    path = Path(filename)
    if not path.exists():
        return DEFAULT_SETTINGS.copy()

    with path.open(encoding="utf-8") as file:
        return validate_settings(json.load(file))


def save_settings(filename, values):
    """Write preferences atomically without replacing a valid file on error."""
    settings = validate_settings(values)
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")

    with temp.open("w", encoding="utf-8") as file:
        json.dump(settings, file, indent=4, ensure_ascii=False)
        file.write("\n")

    temp.replace(path)
    return settings
