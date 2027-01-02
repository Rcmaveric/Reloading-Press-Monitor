# Modules are built and stored in the `modules` folder. This makes it easy to
# create reusable widgets and keep each piece in its own file — when you want
# to tweak something, you only have to open that one module.

from pathlib import Path
import json
import os
import sys
from nicegui import ui, app

# Center dashboard (counter readout and press/reset buttons)
from modules.dashboard import build_dashboard
# Color theme — swap this out per project (matches your desktop theme)
from modules.theme import apply_theme
# Entire top image panel
from modules.image_panel import build_image_panel
# Top menu bar (About, Settings, Restart)
from modules.menu_bar import build_menu_bar
# Bottom input form for logging new entries directly to SQLite
from modules.entry_form import build_entry_form
# Shared SQLite config, storage bootstrap, and AgGrid log views
from modules.db_config import BENCH_COLUMNS, DB_PATH, PHOTOS_DIR
from modules.db_store import ensure_database
from modules.log_grid import build_grid_view
# Popup dialog for changing app settings
from modules.settings_panel import build_settings_dialog
# Loads/saves settings.json so preferences persist across restarts
from modules.settings_store import DEFAULT_SETTINGS, load_settings
# Talks to the Raspberry Pi Pico microcontrollers over USB serial
from modules.serial_bridge import PicoSerialBridge


# =============================================================================
# SERVER-LEVEL SETUP
# Everything out here runs ONCE when you launch the script and is SHARED by
# every browser tab/device that connects (phone, tablet, desktop).
# =============================================================================

# GOTCHA: A plain relative path like Path("data/settings.json") resolves from
# the folder your TERMINAL is in when you run Python, NOT necessarily the
# folder containing main.py.
# __file__ is the path to this script, .resolve() turns it into a full path,
# and .parent gives the folder containing main.py — so `data/` is always found
# no matter where you launch the app from.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"

# Serve target photos so the View Report popup works directly from Press Monitor.
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
app.add_static_files("/group_photos", str(PHOTOS_DIR))

# Unique USB serial numbers so all three Picos can be plugged in at once
# without swapping ports. Update these if you replace a board.
COUNTER_PICO_SN = "7ab473762aeb446f"
FEEDER_PICO_SN = "e665983523915d36"
POWDER_PICO_SN = "e665983523643436"

# Plain bools (like False) and plain ints (like 0) are IMMUTABLE in Python,
# meaning you cannot edit them in place. To reassign this variable from inside
# a function, you MUST declare `global restart_requested` (see below).
restart_requested = False


def restart_application():
    global restart_requested
    restart_requested = True
    app.shutdown()


# QUIRK (dict "box" trick): Store the counter inside a dictionary instead of a
# plain int (`count = 0`). Because a dict is mutable (editable in place):
#   1. Functions can update counter_state["count"] without needing `global`
#      (they're changing what's INSIDE the box, not reassigning the box).
#   2. Passing counter_state into build_dashboard() hands over a reference to
#      the SAME box instead of a stale snapshot copy of the number 0.
counter_state = {
    "count": 0,
    "primer_low": 0,
    "primer_empty": 0,
    "primer_acked": 0,
    "binding": 0,
    "binding_acked": 0,
    "muted": 0,
}

# Shared dict "box" mirroring the Feeder Pico's STATE:{...} JSON payload.
feeder_state = {
    "use_case_feeder": 1,
    "use_bullet_feeder": 1,
    "case_pct": 0,
    "case_auto": 0,
    "case_low": 0,
    "case_empty": 0,
    "case_acked": 0,
    "bullet_pct": 0,
    "bullet_auto": 0,
    "bullet_low": 0,
    "bullet_empty": 0,
    "bullet_acked": 0,
}

# Shared dict "box" mirroring the Powder Level Pico's STATE:{...} JSON payload.
powder_state = {
    "powder_pct": 0,
    "powder_zone": "fault",
    "powder_alarm": 0,
    "powder_muted": 0,
    "powder_acked": 0,
}


def handle_counter_state(data):
    counter_state.update(data)


def handle_feeder_state(data):
    feeder_state.update(data)


def handle_powder_state(data):
    powder_state.update(data)


def handle_hardware_press():
    counter_state["count"] += 1


def handle_hardware_reset():
    counter_state["count"] = 0


# CALLBACKS (no parentheses!): Pass the function name WITHOUT `()` so we hand
# over the recipe to run LATER when the Pico sends PRESS or RESET.
# Writing `handle_hardware_press()` would run it ONCE right now at startup and
# pass `None` instead of the function. (A `lambda` works the same way when you
# need to pass arguments — e.g. `lambda: do_thing(x)` wraps the call in a tiny
# unnamed function so Python waits until the button is clicked to run it.)
counter_bridge = PicoSerialBridge(
    on_press=handle_hardware_press,
    on_reset=handle_hardware_reset,
    on_state=handle_counter_state,
    serial_number=COUNTER_PICO_SN,
)
feeder_bridge = PicoSerialBridge(
    on_state=handle_feeder_state,
    serial_number=FEEDER_PICO_SN,
)
powder_bridge = PicoSerialBridge(
    on_state=handle_powder_state,
    serial_number=POWDER_PICO_SN,
)

# Again, no parentheses — NiceGUI calls these on server start/stop.
app.on_startup(counter_bridge.start)
app.on_shutdown(counter_bridge.stop)
app.on_startup(feeder_bridge.start)
app.on_shutdown(feeder_bridge.stop)
app.on_startup(powder_bridge.start)
app.on_shutdown(powder_bridge.stop)


# HTTP API endpoints (server-level, usable by scripts or external tools)
@app.post("/api/counter/increment")
def api_increment_counter():
    counter_state["count"] += 1
    return {"count": counter_state["count"]}


@app.post("/api/counter/reset")
def api_reset_counter():
    counter_state["count"] = 0
    # Keep the Pico in sync too (safe to call even if no Pico is plugged in;
    # PicoSerialBridge.send() uses a thread lock and skips if closed).
    counter_bridge.send("RESET")
    return {"count": counter_state["count"]}


@app.get("/api/counter")
def api_get_counter():
    return {"count": counter_state["count"]}


# =============================================================================
# PAGE-LEVEL SETUP
# Everything inside @ui.page("/") runs FRESH every time a browser tab opens or
# refreshes. Each tablet/phone gets its own widgets, its own timer, and its own
# copies of `last_seen_count` / `last_seen_feeder` / `last_seen_powder`, all
# reading from the shared state dicts above.
# =============================================================================

@ui.page("/")
def main_page():
    apply_theme()
    ensure_database(DB_PATH)

    # Re-read settings.json on every page load so changes apply on refresh.
    try:
        settings = load_settings(SETTINGS_FILE)
    except (OSError, ValueError) as error:
        ui.notify(
            f"Could not read settings: {error}. Showing defaults.",
            type="warning",
            multi_line=True,
        )
        # QUIRK: Always use .copy() when falling back to a default dict.
        # Without .copy(), changing `settings` later would accidentally modify
        # the shared DEFAULT_SETTINGS template for future page loads.
        settings = DEFAULT_SETTINGS.copy()

    ui.page_title(settings["application_name"])

    def push_hardware_settings(saved):
        """Send updated configs ONLY to Picos whose settings actually changed."""
        counter_cfg = {
            "use_ir_drop_sensor": saved["counter_use_ir_drop_sensor"],
            "use_limit_switches": saved["counter_use_limit_switches"],
            "use_primer_ldr": saved["counter_use_primer_ldr"],
            "use_vibrators": saved["counter_use_vibrators"],
            "vib_pulse_ms": saved["counter_vib_pulse_ms"],
            "bind_s": saved["counter_bind_s"],
            "primer_low_s": saved["counter_primer_low_s"],
            "primer_empty_s": saved["counter_primer_empty_s"],
        }
        prev_counter_cfg = {
            "use_ir_drop_sensor": settings["counter_use_ir_drop_sensor"],
            "use_limit_switches": settings["counter_use_limit_switches"],
            "use_primer_ldr": settings["counter_use_primer_ldr"],
            "use_vibrators": settings["counter_use_vibrators"],
            "vib_pulse_ms": settings["counter_vib_pulse_ms"],
            "bind_s": settings["counter_bind_s"],
            "primer_low_s": settings["counter_primer_low_s"],
            "primer_empty_s": settings["counter_primer_empty_s"],
        }
        feeder_cfg = {
            "use_case_feeder": saved["feeder_use_case"],
            "use_bullet_feeder": saved["feeder_use_bullet"],
            "low_s": saved["feeder_low_s"],
            "empty_s": saved["feeder_empty_s"],
        }
        prev_feeder_cfg = {
            "use_case_feeder": settings["feeder_use_case"],
            "use_bullet_feeder": settings["feeder_use_bullet"],
            "low_s": settings["feeder_low_s"],
            "empty_s": settings["feeder_empty_s"],
        }
        powder_cfg = {
            "empty_cm": saved["powder_empty_cm"],
            "full_cm": saved["powder_full_cm"],
            "max_valid_cm": saved["powder_max_valid_cm"],
            "yellow_pct": saved["powder_yellow_pct"],
            "red_pct": saved["powder_red_pct"],
            "red_alarm_s": saved["powder_red_alarm_s"],
        }
        prev_powder_cfg = {
            "empty_cm": settings["powder_empty_cm"],
            "full_cm": settings["powder_full_cm"],
            "max_valid_cm": settings["powder_max_valid_cm"],
            "yellow_pct": settings["powder_yellow_pct"],
            "red_pct": settings["powder_red_pct"],
            "red_alarm_s": settings["powder_red_alarm_s"],
        }
        if counter_cfg != prev_counter_cfg:
            counter_bridge.send("SET_CONFIG:" + json.dumps(counter_cfg))
        if feeder_cfg != prev_feeder_cfg:
            feeder_bridge.send("SET_CONFIG:" + json.dumps(feeder_cfg))
        if powder_cfg != prev_powder_cfg:
            powder_bridge.send("SET_CONFIG:" + json.dumps(powder_cfg))
        settings.update(saved)

    # ui.navigate.reload is passed WITHOUT () so it only reloads the page when
    # the user clicks Apply in the settings dialog.
    open_settings = build_settings_dialog(
        SETTINGS_FILE,
        on_apply=ui.navigate.reload,
        on_hardware_save=push_hardware_settings,
    )
    build_menu_bar(
        restart_application,
        settings_action=open_settings,
        about_description="Modular reloading press dashboard built with NiceGUI & MicroPython.",
    )

    # Pre-declare these as None because:
    #   1. Helper functions below reference them BEFORE the tabs/widgets exist.
    #   2. Optional tabs/forms might be disabled in settings.json.
    # Checking `if ... is not None:` prevents crashes when a widget is hidden.
    set_counter_display = None
    set_level_display = None
    set_form_field = None
    slider_controls = {}
    warning_setters = {}
    last_seen_feeder = {"value": None}  # None forces an initial sync on page load!
    last_seen_powder = {"value": None}

    # Same dict "box" trick as counter_state, scoped to THIS browser tab only.
    # Lets sync_counter() update the stored value without needing `nonlocal`.
    last_seen_count = {"value": None}

    def sync_counter():
        last_seen_count["value"] = counter_state.copy()
        if set_counter_display is not None:
            set_counter_display(counter_state["count"])
        if set_form_field is not None:
            set_form_field("rounds_loaded", counter_state["count"])
        if "Low Primers" in warning_setters:
            warning_setters["Low Primers"](
                status_for(counter_state["primer_low"], counter_state["primer_empty"])
            )
        if "Binding" in warning_setters:
            warning_setters["Binding"]("empty" if counter_state["binding"] else "ok")

    def reset_counter():
        counter_state["count"] = 0
        sync_counter()
        counter_bridge.send("RESET")  # Also zeroes the Pico when connected

    # Maps the Pico's two 0/1 flags to the 3-state string status_button() expects.
    def status_for(low, empty):
        if empty:
            return "empty"
        if low:
            return "low"
        return "ok"

    # WHY A TIMER? Hardware events (counter_bridge / feeder_bridge / powder_bridge)
    # and API calls (/api/...) run outside the browser UI loop. They can update
    # shared dicts, but they can't directly redraw a user's screen. Every 0.1s this
    # tab checks whether any dict changed and only updates the UI when it differs.
    def poll_counter():
        if counter_state != last_seen_count["value"]:
            sync_counter()
        if feeder_state != last_seen_feeder["value"]:
            sync_feeder()
        if powder_state != last_seen_powder["value"]:
            sync_powder()

    ui.timer(0.1, poll_counter)

    def increment_counter():
        counter_state["count"] += 1
        sync_counter()

    # Syncs this tab's feeder sliders, Auto switches, and warning buttons from
    # feeder_state. .copy() is required so last_seen_feeder keeps a snapshot
    # instead of pointing at the exact same live dict (which would always match!).
    def sync_feeder():
        last_seen_feeder["value"] = feeder_state.copy()
        if "case" in slider_controls:
            set_case_speed, set_case_auto = slider_controls["case"]
            set_case_speed(feeder_state["case_pct"])
            set_case_auto(feeder_state["case_auto"])
        if "bullet" in slider_controls:
            set_bullet_speed, set_bullet_auto = slider_controls["bullet"]
            set_bullet_speed(feeder_state["bullet_pct"])
            set_bullet_auto(feeder_state["bullet_auto"])
        if "Low Cases" in warning_setters:
            warning_setters["Low Cases"](status_for(feeder_state["case_low"], feeder_state["case_empty"]))
        if "Low Bullets" in warning_setters:
            warning_setters["Low Bullets"](status_for(feeder_state["bullet_low"], feeder_state["bullet_empty"]))

    # Syncs this tab's Powder Level gauge and Low Powder indicator from powder_state.
    def sync_powder():
        last_seen_powder["value"] = powder_state.copy()
        if set_level_display is not None:
            set_level_display(powder_state["powder_pct"] / 100.0)
        if "Low Powder" in warning_setters:
            zone = powder_state["powder_zone"]
            if zone == "fault":
                warning_setters["Low Powder"]("fault")
            elif zone == "empty" or powder_state["powder_alarm"]:
                warning_setters["Low Powder"]("empty")
            elif zone == "low":
                warning_setters["Low Powder"]("low")
            else:
                warning_setters["Low Powder"]("ok")

    # Anti-ping-pong rule: updating a slider/switch from Python still fires
    # on_change, so only send a command back to the Pico when the value differs.
    def send_case_speed(pct):
        if pct != feeder_state["case_pct"]:
            feeder_bridge.send(f"CASE_SPEED:{pct}")

    def send_case_auto(enabled):
        if int(enabled) != feeder_state["case_auto"]:
            feeder_bridge.send(f"CASE_AUTO:{int(enabled)}")

    def send_bullet_speed(pct):
        if pct != feeder_state["bullet_pct"]:
            feeder_bridge.send(f"BULLET_SPEED:{pct}")

    def send_bullet_auto(enabled):
        if int(enabled) != feeder_state["bullet_auto"]:
            feeder_bridge.send(f"BULLET_AUTO:{int(enabled)}")

    def handle_warning_reset(label):
        # Route each warning button's reset command to the Pico that owns that latch.
        if label in ("Low Cases", "Low Bullets"):
            feeder_bridge.send("RESET_LATCH")
        elif label == "Low Powder":
            powder_bridge.send("RESET_LATCH")
        elif label in ("Low Primers", "Binding"):
            counter_bridge.send("RESET_LATCH")
        else:
            ui.notify(f"{label} acknowledged")

    # Shared SQLite view state & refreshers for this browser tab.
    # Every grid and dropdown registers a refresher so saving a batch or
    # toggling a Favorite keeps Dashboard, Pet Loads, and Log in sync.
    db_state = {"cartridge": "All"}
    db_refreshers = []

    def refresh_db_views():
        for refresher in db_refreshers:
            refresher()

    with ui.tabs().classes("w-full").props("active-color=white indicator-color=info") as tabs:
        dashboard_tab = ui.tab("Dashboard")
        spares_tab = ui.tab("Pet Loads (Favorites)") if settings["show_spares_tab"] else None
        inventory_tab = ui.tab("Reloading Log") if settings["show_inventory_tab"] else None

    with ui.tab_panels(tabs, value=dashboard_tab).classes("w-full"):

        with ui.tab_panel(dashboard_tab).classes("p-0"):
            slider_controls = build_image_panel(
                settings=settings,
                on_case_speed=send_case_speed,
                on_case_auto=send_case_auto,
                on_case_feed=lambda active: feeder_bridge.send(f"CASE_FEED:{int(active)}"),
                on_bullet_speed=send_bullet_speed,
                on_bullet_auto=send_bullet_auto,
                on_bullet_feed=lambda active: feeder_bridge.send(f"BULLET_FEED:{int(active)}"),
            )

            set_counter_display, warning_setters, set_level_display = build_dashboard(
                counter_state,
                on_reset=reset_counter,
                on_increment=increment_counter,
                settings=settings,
                on_warning_reset=handle_warning_reset,
                on_buzz_primer=(
                    (lambda active: counter_bridge.send(f"BUZZ_PRIMER:{int(active)}"))
                    if settings["counter_use_vibrators"]
                    else None
                ),
                on_buzz_powder=(
                    (lambda active: counter_bridge.send(f"BUZZ_POWDER:{int(active)}"))
                    if settings["counter_use_vibrators"]
                    else None
                ),
            )

            if settings["show_input_form"]:
                # build_entry_form returns (refresh_cartridges, set_form_field) so
                # sync_counter() pushes the live Pico count straight into rounds_loaded.
                refresh_cartridges, set_form_field = build_entry_form(
                    db_state,
                    refresh_db_views,
                    title="New Entry",
                )
                db_refreshers.append(refresh_cartridges)

        if spares_tab is not None:
            with ui.tab_panel(spares_tab).classes("p-2"):
                ui.label(
                    "Synced from Reloading Log via the Fav checkbox. "
                    "Unchecking Fav or clicking 'Unstar Selected' keeps the original log row."
                ).classes("text-xs text-grey-5 mb-2")
                db_refreshers.append(
                    build_grid_view(
                        BENCH_COLUMNS,
                        True,
                        db_state,
                        refresh_db_views,
                        show_report=True,
                        show_export=False,
                    )
                )

        if inventory_tab is not None:
            with ui.tab_panel(inventory_tab).classes("p-2"):
                db_refreshers.append(
                    build_grid_view(
                        BENCH_COLUMNS,
                        False,
                        db_state,
                        refresh_db_views,
                        show_report=True,
                        show_export=False,
                    )
                )


# Only runs when you execute this file directly (`python main.py`), not if
# another script imports something from it.
if __name__ == "__main__":
    # Wrap ui.run() in try / except / finally so Ctrl+C closes cleanly instead
    # of printing a messy KeyboardInterrupt traceback.
    try:
        ui.run(
            title="Reloading Press Monitor",
            # 0.0.0.0 listens on all network interfaces (phone/tablet/Wi-Fi access).
            # 127.0.0.1 restricts access to the Raspberry Pi itself.
            host="0.0.0.0",
            # host="127.0.0.1",
            port=8081,
            # Keep reload=False with USB serial hardware so NiceGUI doesn't spawn
            # an extra watcher process that fights over the serial port.
            reload=False,
            # show=False prevents trying to open a desktop browser on a headless Pi.
            show=False,
        )
    except KeyboardInterrupt:
        # Cancel any pending restart if you manually stopped the app with Ctrl+C.
        restart_requested = False
        print("\nPress Monitor stopped (Ctrl+C).")
    finally:
        # Always close the USB serial connection on exit, even if shutdown was
        # interrupted before NiceGUI fired app.on_shutdown. Safe to call twice.
        counter_bridge.stop()
        feeder_bridge.stop()
        powder_bridge.stop()

    # After app.shutdown() exits ui.run(), replace this process with a brand
    # new copy of itself using the same Python interpreter and arguments.
    if restart_requested:
        os.execv(sys.executable, [sys.executable, *sys.argv])
