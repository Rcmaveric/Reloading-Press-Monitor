"""Validated JSON storage for local GUI presentation preferences."""

import json
from pathlib import Path


# Master template of every allowed setting and its default value/type.
# validate_settings() uses this dict to fill missing keys AND enforce types.
DEFAULT_SETTINGS = {
    "application_name": "Press Monitor: Computer",
    "logo_file": "logo5_2.png",
    "camera_mode": "placeholder",

    "cam1_name": "Camera 1",
    "cam1_device": "",
    "cam1_placeholder": "sample1.jpg",

    "cam2_name": "Camera 2",
    "cam2_device": "",
    "cam2_placeholder": "sample2.png",

    "show_sliders": True,
    "show_counter": True,
    "show_logo": True,
    "show_status_indicators": True,
    "show_level": True,
    "show_input_form": True,
    "show_spares_tab": True,
    "show_inventory_tab": True,

    # Individual warning toggles (default True so older settings.json files
    # load smoothly with all warnings visible until you toggle them off).
    "show_warning_low_cases": True,
    "show_warning_low_powder": True,
    "show_warning_low_primers": True,
    "show_warning_low_bullets": True,
    "show_warning_binding": True,

    # Counter Pico feature toggles (default Basic mode; toggles auto-reboot Pico)
    "counter_use_ir_drop_sensor": False,
    "counter_use_limit_switches": False,
    "counter_use_primer_ldr": False,
    "counter_use_vibrators": False,

    # Counter Pico timings (apply live with NO reboot; test vs. operational noted)
    "counter_vib_pulse_ms": 300,     # Auto vibrator pulse (ms)
    "counter_bind_s": 4,             # Test: 4s | Operational: 10–15s
    "counter_primer_low_s": 3,       # Test: 3s | Operational: 60–120s
    "counter_primer_empty_s": 6,     # Test: 6s | Operational: 120–240s

    # Feeder / Motor Control Pico channel toggles (toggles auto-reboot Pico)
    "feeder_use_case": True,
    "feeder_use_bullet": True,

    # Feeder / Motor Control Pico watchdog timings (apply live with NO reboot)
    "feeder_low_s": 5,               # Test: 5s | Operational: 120s (2 min)
    "feeder_empty_s": 10,            # Test: 10s | Operational: 300s (5 min)

    # Powder Level Pico calibration & zone thresholds (apply live on save)
    "powder_empty_cm": 10.0,
    "powder_full_cm": 3.0,
    "powder_max_valid_cm": 20.0,
    "powder_yellow_pct": 40,
    "powder_red_pct": 10,
    "powder_red_alarm_s": 3,         # Test: 3s | Operational: 10–30s
}

# Choice dictionaries map {saved_value: label_shown_in_settings_ui}.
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
    "show_spares_tab": "Pet Loads (Favorites)",
    "show_inventory_tab": "Reloading Log",
}

# Individual warning toggles shown inside Settings and used by dashboard.py.
# To add/remove a warning later, update BOTH DEFAULT_SETTINGS above and this dict.
WARNING_OPTIONS = {
    "show_warning_low_cases": "Low Cases",
    "show_warning_low_powder": "Low Powder",
    "show_warning_low_primers": "Low Primers",
    "show_warning_low_bullets": "Low Bullets",
    "show_warning_binding": "Binding",
}

COUNTER_FEATURE_OPTIONS = {
    "counter_use_ir_drop_sensor": "IR drop sensor (KY-032 on GP16)",
    "counter_use_limit_switches": "Limit switches & binding (GP6/GP7)",
    "counter_use_primer_ldr": "Primer LDR watchdog (GP26)",
    "counter_use_vibrators": "Vibrators & buzz buttons (GP2/GP3)",
}

FEEDER_FEATURE_OPTIONS = {
    "feeder_use_case": "Case Feeder channel (GP20/GP28/LEDs)",
    "feeder_use_bullet": "Bullet Feeder channel (GP22/GP27/LEDs)",
}


# Project root's `assets/` folder anchored to this file's location
# (settings_store.py is inside modules/, so .parent.parent is the project root).
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# Set (not list) for fast membership checks (`suffix in LOGO_EXTENSIONS`).
LOGO_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def is_logo_filename(name):
    """Accept only local image basenames beginning with 'logo'."""
    # Blocks path separators (/ and \) so a crafted setting can't point outside assets/.
    return (
        isinstance(name, str)
        and "/" not in name
        and "\\" not in name
        and name.lower().startswith("logo")
        and Path(name).suffix.lower() in LOGO_EXTENSIONS
        and name == Path(name).name
    )


def resolve_logo_file(name, assets_dir=ASSETS_DIR):
    """Find a logo within the assets directory, or return None if unavailable."""
    if not is_logo_filename(name):
        return None

    root = Path(assets_dir).resolve()
    path = root / name
    # Second safety check: verify the resolved file still lives directly inside root.
    if path.is_file() and path.resolve().parent == root:
        return path
    return None


def list_logo_files(assets_dir=ASSETS_DIR):
    """Discover logo images each time the settings dialog is opened."""
    root = Path(assets_dir)
    if not root.is_dir():
        return []
    # key=str.casefold sorts alphabetically while ignoring uppercase/lowercase.
    return sorted(
        (path.name for path in root.iterdir()
         if resolve_logo_file(path.name, root) is not None),
        key=str.casefold,
    )


def list_placeholder_files(assets_dir=ASSETS_DIR):
    """Return sorted image filenames directly inside assets_dir."""
    root = Path(assets_dir)

    if not root.is_dir():
        return []

    return sorted(
        path.name
        for path in root.iterdir()
        if path.is_file()
        and path.suffix.lower() in LOGO_EXTENSIONS
        and path.resolve().parent == root.resolve()
    )


def validate_settings(values):
    """Fill missing preferences with defaults; reject invalid known values."""
    if not isinstance(values, dict):
        raise ValueError("Settings must be a JSON object")

    # Always copy DEFAULT_SETTINGS so edits don't mutate the shared template.
    settings = DEFAULT_SETTINGS.copy()
    for key, default in DEFAULT_SETTINGS.items():
        if key in values:
            value = values[key]
            # QUIRK: Using `type(value) is not type(default)` instead of
            # `isinstance()` is intentional! In Python, `bool` is a subclass of
            # `int`, so isinstance(True, int) is True. Exact type matching
            # rejects saving 1 for a bool or True for an int.
            if type(value) is not type(default):
                raise ValueError(f"Invalid value for {key}")
            settings[key] = value

    settings["application_name"] = settings["application_name"].strip()
    if not settings["application_name"]:
        raise ValueError("Application name cannot be empty")
    if not is_logo_filename(settings["logo_file"]):
        raise ValueError("Invalid logo filename")
    if settings["camera_mode"] not in CAMERA_MODES:
        raise ValueError("Invalid camera display mode")
    if settings["powder_empty_cm"] <= settings["powder_full_cm"]:
        raise ValueError("Powder Empty distance must be greater than Full distance")
    if settings["powder_max_valid_cm"] < settings["powder_empty_cm"]:
        raise ValueError("Powder Max Valid distance must be >= Empty distance")
    if not (0 <= settings["powder_red_pct"] < settings["powder_yellow_pct"] <= 100):
        raise ValueError("Powder thresholds must satisfy 0 <= Red < Yellow <= 100")
    if settings["powder_red_alarm_s"] < 1:
        raise ValueError("Powder Red alarm delay must be >= 1 second")
    if settings["counter_vib_pulse_ms"] < 50:
        raise ValueError("Vibrator pulse must be >= 50 ms")
    if settings["counter_bind_s"] < 1:
        raise ValueError("Binding timeout must be >= 1 second")
    if settings["counter_primer_low_s"] < 1 or settings["counter_primer_empty_s"] <= settings["counter_primer_low_s"]:
        raise ValueError("Primer timers must satisfy 1 <= Low < Empty (seconds)")
    if settings["feeder_low_s"] < 1 or settings["feeder_empty_s"] <= settings["feeder_low_s"]:
        raise ValueError("Feeder timers must satisfy 1 <= Low < Empty (seconds)")

    return settings


def load_settings(filename):
    path = Path(filename)
    if not path.exists():
        # Return a fresh copy so callers can't accidentally mutate DEFAULT_SETTINGS.
        return DEFAULT_SETTINGS.copy()

    with path.open(encoding="utf-8") as file:
        return validate_settings(json.load(file))


def save_settings(filename, values):
    """Write preferences atomically without replacing a valid file on error."""
    settings = validate_settings(values)
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a .tmp file first, then swap it in place (atomic replace) so a
    # crash or power loss mid-write won't corrupt settings.json.
    temp = path.with_suffix(path.suffix + ".tmp")

    with temp.open("w", encoding="utf-8") as file:
        json.dump(settings, file, indent=4, ensure_ascii=False)
        file.write("\n")

    temp.replace(path)
    return settings
