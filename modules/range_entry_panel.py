"""Reusable multi-trip Range Notes & Individual Shots entry panel (Database Buddy).

Sits directly beneath the Range Notes grid so you can:
1. Check any load row in the grid above to make it the active load.
2. Pick an existing Range Trip (`range_sessions`) from the trip dropdown, start
   a `+ New Trip`, or delete an unwanted trip (preserving Load Data).
3. View & edit that trip's Range / Test Information fields and upload a target
   photo from any device into `group_photos/<cartridge>/<date>/<id>_<load_id>.<ext>`.
4. Log and delete individual FPS readings on the selected trip (auto-computing
   FT-LBS, PF, AVG, StdDev, Min, Max, and Spread live from `shots`).
"""

import re
from datetime import date
from pathlib import Path
from nicegui import ui
from modules.db_config import PHOTOS_DIR, RANGE_FORM_FIELDS
from modules.db_store import (
    add_shot,
    create_range_session,
    delete_session,
    delete_shot,
    fetch_rows,
    fetch_sessions_for_log,
    fetch_shots_for_log,
    update_range_info,
)

# =============================================================================
# PHOTO PATH HELPERS
# =============================================================================


def sanitize_path_part(text, fallback):
    """Turn arbitrary labels ('.270', '2/18/2017 15:19') into safe folder names."""
    raw = str(text or "").strip()
    # Keep only the date portion if a timestamp like '2017-07-31 16:06' is stored.
    if " " in raw and any(ch.isdigit() for ch in raw.split()[0]):
        raw = raw.split()[0]
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-_")
    return cleaned or fallback


def build_photo_rel_path(row, original_filename):
    """Build organized relative path: `<cartridge>/<date>/<id>_<load_id>.<ext>`."""
    cartridge = sanitize_path_part(row.get("cartridge"), "unsorted")
    date_part = sanitize_path_part(row.get("date_fired"), date.today().isoformat())
    load_part = sanitize_path_part(row.get("load_id"), "group")
    ext = Path(original_filename or "photo.jpg").suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
        ext = ".jpg"
    return Path(cartridge) / date_part / f"{row['id']}_{load_part}{ext}"


# =============================================================================
# MULTI-TRIP RANGE & SHOT ENTRY PANEL BUILDER
# =============================================================================


def build_range_entry_panel(state, on_saved, photos_dir=PHOTOS_DIR):
    """Build the multi-trip Range Info + Shot Logger card; return (refresh_panel, select_load)."""
    active = {
        "log_id": None,
        "session_id": None,
        "row_map": {},
        "session_map": {},
    }
    range_widgets = {}
    suppress_session_event = {"on": False}

    def active_load():
        return active["row_map"].get(active["log_id"])

    def active_session():
        return active["session_map"].get(active["session_id"])

    def populate_range_fields(sess):
        """Fill Range Info inputs from the active `range_sessions` row."""
        for col, widget in range_widgets.items():
            widget.set_value("" if sess is None else (sess.get(col) or ""))

    def reload_sessions(preserve_session=True):
        """Load all `range_sessions` for the active load into the Range Trip dropdown."""
        load = active_load()
        if load is None:
            active["session_map"] = {}
            active["session_id"] = None
            suppress_session_event["on"] = True
            try:
                session_select.set_options({}, value=None)
                session_select.update()
            finally:
                suppress_session_event["on"] = False
            populate_range_fields(None)
            return

        sessions = fetch_sessions_for_log(load["id"])
        active["session_map"] = {sess["id"]: sess for sess in sessions}
        if not preserve_session or active["session_id"] not in active["session_map"]:
            active["session_id"] = sessions[0]["id"] if sessions else None

        options = {}
        for sess in sessions:
            parts = [
                f"Trip #{sess['id']}",
                sess.get("date_fired") or "undated",
                sess.get("weapon") or "",
                f"{sess.get('shot_count', 0)} shots",
            ]
            options[sess["id"]] = " | ".join(part for part in parts if part)

        suppress_session_event["on"] = True
        try:
            session_select.set_options(options, value=active["session_id"])
            session_select.update()
        finally:
            suppress_session_event["on"] = False

        populate_range_fields(active_session())

    @ui.refreshable
    def render_shots():
        """Redraw the linked individual shots table for the active Range Trip."""
        load = active_load()
        if load is None:
            ui.label("Check a row in Range Notes above to view, add, or edit range trips.").classes(
                "text-xs text-grey-5 italic"
            )
            return

        sess = active_session()
        if sess is None:
            ui.label("No range trips recorded for this load yet — click '+ New Trip' or log an FPS!").classes(
                "text-xs text-grey-5 italic"
            )
            return

        shots = fetch_shots_for_log(load["id"], session_id=sess["id"])
        if not shots:
            ui.label(f"No individual shots recorded for Trip #{sess['id']} yet — enter an FPS above!").classes(
                "text-xs text-grey-5 italic"
            )
            return

        table_columns = [
            {"name": "shot_num", "label": "#", "field": "shot_num", "align": "right"},
            {"name": "fps", "label": "FPS", "field": "fps", "align": "right"},
            {"name": "ft_lbs", "label": "FT-LBS", "field": "ft_lbs", "align": "right"},
            {"name": "power_factor", "label": "PF", "field": "power_factor", "align": "right"},
            {"name": "actions", "label": "", "field": "actions", "align": "center"},
        ]
        table_rows = [
            {
                "id": shot["id"],
                "shot_num": shot["shot_num"],
                "fps": f"{shot['fps']:g}",
                "ft_lbs": f"{shot['ft_lbs']:g}",
                "power_factor": f"{shot['power_factor']:g}",
            }
            for shot in shots
        ]
        shots_table = ui.table(
            columns=table_columns,
            rows=table_rows,
            row_key="id",
            pagination=0,
            pagination_controls=False,
        ).classes("w-full").props("dense flat bordered")
        shots_table.add_slot(
            "body-cell-actions",
            """
            <q-td :props="props" class="text-center">
                <q-btn dense flat round size="xs" color="negative" icon="delete"
                       @click="$parent.$emit('delete_shot', props.row.id)" />
            </q-td>
            """,
        )
        shots_table.on("delete_shot", lambda e: handle_delete_shot(e.args))

    def refresh_panel(rebuild_shots=True, preserve_session=True):
        """Reload active load banner, Range Trip dropdown, fields, and linked shots."""
        rows = fetch_rows(cartridge=state["cartridge"], favorites_only=False)
        active["row_map"] = {row["id"]: row for row in rows}
        if active["log_id"] not in active["row_map"]:
            active["log_id"] = None
            active["session_id"] = None

        row = active_load()
        reload_sessions(preserve_session=preserve_session)
        if row is not None:
            sess = active_session()
            trip_tag = f"Trip #{sess['id']}" if sess else "No trip yet"
            header_label.set_text(
                f"Active Load: #{row['id']} ({trip_tag}) — {row.get('cartridge', '')} "
                f"{row.get('load_id', '')} | {row.get('bullet_weight', '')}gr {row.get('bullet_type', '')} | "
                f"{row.get('powder_weight', '')}gr {row.get('powder_type', '')}"
            )
        else:
            header_label.set_text("Active Load: none selected — check a row in Range Notes above.")

        if rebuild_shots:
            render_shots.refresh()

    def select_load(log_id):
        """Jump the panel to a checked batch row ID from the Range Notes grid."""
        changed = log_id != active["log_id"]
        active["log_id"] = log_id
        if changed:
            active["session_id"] = None
        refresh_panel(rebuild_shots=True, preserve_session=not changed)

    def handle_session_change(event):
        """Switch displayed range fields & shots when the user picks another Range Trip."""
        if suppress_session_event["on"]:
            return
        if event.value == active["session_id"]:
            return
        active["session_id"] = event.value
        row = active_load()
        sess = active_session()
        if row is not None:
            trip_tag = f"Trip #{sess['id']}" if sess else "No trip yet"
            header_label.set_text(
                f"Active Load: #{row['id']} ({trip_tag}) — {row.get('cartridge', '')} "
                f"{row.get('load_id', '')} | {row.get('bullet_weight', '')}gr {row.get('bullet_type', '')} | "
                f"{row.get('powder_weight', '')}gr {row.get('powder_type', '')}"
            )
        populate_range_fields(sess)
        render_shots.refresh()

    def handle_new_session():
        """Create a brand-new range trip linked to the currently checked load."""
        load = active_load()
        if load is None:
            ui.notify("Check a load in Range Notes above first!", type="warning")
            return
        new_sid = create_range_session(load["id"], {"date_fired": date.today().isoformat()})
        active["session_id"] = new_sid
        ui.notify(f"Started Trip #{new_sid} for Load #{load['id']}", type="positive")
        on_saved()

    def handle_delete_session():
        """Delete the active range trip (and its shots), preserving Load Data."""
        sess = active_session()
        if sess is None:
            ui.notify("No range trip selected to delete.", type="warning")
            return
        sid = sess["id"]
        delete_session(sid)
        active["session_id"] = None
        ui.notify(f"Deleted Trip #{sid} (Load Data preserved)")
        on_saved()

    def handle_save_range_info():
        """Save updated Range / Test fields onto the active range trip."""
        log_id = active["log_id"]
        if log_id is None:
            ui.notify("Check a load in Range Notes above first!", type="warning")
            return
        payload = {
            col: "" if widget.value is None else str(widget.value).strip()
            for col, widget in range_widgets.items()
        }
        active["session_id"] = update_range_info(
            log_id, payload, session_id=active["session_id"]
        )
        ui.notify(f"Saved Trip #{active['session_id']} for Load #{log_id}", type="positive")
        on_saved()

    async def handle_photo_upload(event):
        """Save an uploaded target photo onto the active range trip."""
        load = active_load()
        if load is None:
            ui.notify("Check a load first before uploading a photo!", type="warning")
            upload_dialog.close()
            return
        orig_name = event.file.name
        data = await event.file.read()

        sess = active_session() or {}
        photo_meta = {**load, "date_fired": sess.get("date_fired") or date.today().isoformat()}
        rel_path = build_photo_rel_path(photo_meta, orig_name)
        dest = photos_dir / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

        rel_str = rel_path.as_posix()
        active["session_id"] = update_range_info(
            load["id"], {"group_photo": rel_str}, session_id=active["session_id"]
        )
        if "group_photo" in range_widgets:
            range_widgets["group_photo"].set_value(rel_str)
        upload_dialog.close()
        ui.notify(f"Saved photo -> {rel_str} (Trip #{active['session_id']})", type="positive")
        on_saved()

    def handle_open_upload():
        """Open the device file picker only when a load is checked."""
        if active["log_id"] is None:
            ui.notify("Check a load first before choosing a photo!", type="warning")
            return
        upload_widget.reset()
        upload_dialog.open()

    def handle_add_shot():
        """Append one FPS shot to the active Range Trip and recompute live stats."""
        log_id = active["log_id"]
        if log_id is None:
            ui.notify("Check a load in Range Notes above first!", type="warning")
            return
        raw_fps = (fps_input.value or "").strip()
        try:
            fps_val = float(raw_fps)
            if fps_val <= 0:
                raise ValueError
        except ValueError:
            ui.notify("Enter a valid positive FPS number", type="warning")
            return
        active["session_id"] = add_shot(log_id, fps_val, session_id=active["session_id"])
        fps_input.set_value("")
        ui.notify(f"Logged {fps_val:g} FPS on Trip #{active['session_id']} (stats updated!)")
        on_saved()

    def handle_delete_shot(shot_id):
        """Delete one shot reading from the active Range Trip and recalculate stats."""
        log_id = active["log_id"]
        if log_id is None:
            return
        delete_shot(shot_id, log_id, session_id=active["session_id"])
        # Notify BEFORE on_saved() clears the container holding this delete button.
        ui.notify("Shot deleted (stats recalculated)")
        on_saved()

    # Compact upload dialog opened by clicking the Photo File picker button
    with ui.dialog() as upload_dialog:
        with ui.card().classes("w-96 max-w-full gap-3"):
            ui.label("Upload Target Photo").classes("text-lg font-medium")
            ui.label(
                "Saves organized under group_photos/<cartridge>/<date>/<id>_<load_id>.jpg"
            ).classes("text-xs text-grey-5")
            upload_widget = ui.upload(
                on_upload=handle_photo_upload,
                auto_upload=True,
                max_files=1,
            ).props('accept="image/*"').classes("w-full")
            with ui.row().classes("w-full justify-end"):
                ui.button("Close", on_click=upload_dialog.close).props("flat color=grey-3")

    with ui.card().classes("w-full mt-2 gap-3"):
        with ui.row().classes("w-full items-center justify-between gap-3 flex-wrap"):
            ui.label("Range Info & Shot Logger").classes("text-lg font-medium")
            with ui.row().classes("items-center gap-2 flex-wrap"):
                session_select = ui.select(
                    options={},
                    label="Range Trip",
                    on_change=handle_session_change,
                ).classes("w-80 max-w-full").props("dense outlined")
                ui.button("+ New Trip", icon="add", on_click=handle_new_session).props(
                    "dense outline size=sm color=positive"
                )
                ui.button(icon="delete_outline", on_click=handle_delete_session).props(
                    "dense flat round size=sm color=negative"
                ).tooltip("Delete active trip (keeps Load Data)")

        header_label = ui.label(
            "Active Load: none selected — check a row in Range Notes above."
        ).classes("text-sm text-rose-300 font-medium")

        with ui.grid(columns=2).classes("w-full gap-4 items-start"):
            # Left side: Range / Test Metadata editor (with Photo File picker)
            with ui.column().classes("w-full gap-2"):
                ui.label("Range / Test Info").classes("text-sm font-medium text-grey-3")
                with ui.row().classes("w-full gap-2 flex-wrap items-end"):
                    for col, label, kind in RANGE_FORM_FIELDS:
                        if col == "group_photo":
                            with ui.input(label=label, value="").classes("w-60").props(
                                "dense outlined readonly"
                            ) as photo_input:
                                with photo_input.add_slot("append"):
                                    ui.icon("folder_open").on("click", handle_open_upload).classes(
                                        "cursor-pointer"
                                    )
                                photo_input.on("click", handle_open_upload)
                            range_widgets[col] = photo_input
                        elif kind == "date":
                            range_widgets[col] = (
                                ui.date_input(label=label, value="").classes("w-40").props("dense outlined")
                            )
                        elif kind == "wide":
                            range_widgets[col] = (
                                ui.input(label=label, value="").classes("w-full").props("dense outlined")
                            )
                        else:
                            range_widgets[col] = (
                                ui.input(label=label, value="").classes("w-32").props("dense outlined")
                            )
                with ui.row().classes("w-full justify-end gap-2 mt-1"):
                    ui.button("Choose Photo", icon="add_a_photo", on_click=handle_open_upload).props(
                        "dense outline color=grey-2"
                    )
                    ui.button("Save Range Info", icon="save", on_click=handle_save_range_info).props(
                        "dense unelevated color=primary text-color=white"
                    )

            # Right side: Linked Individual Shots viewer + Quick Add FPS (adaptive height)
            with ui.column().classes("w-full gap-2"):
                ui.label("Individual Shots (auto-calculates FT-LBS, PF, AVG, SD, ES)").classes(
                    "text-sm font-medium text-grey-3"
                )
                with ui.row().classes("w-full items-center gap-2 flex-wrap"):
                    fps_input = (
                        ui.input(label="Shot FPS (press Enter to log)")
                        .classes("w-56")
                        .props("dense outlined")
                    )
                    fps_input.on("keydown.enter", handle_add_shot)
                    ui.button("+ Add Shot", on_click=handle_add_shot).props("dense outline color=grey-2")
                with ui.column().classes("w-full"):
                    render_shots()

    refresh_panel(rebuild_shots=False)
    return refresh_panel, select_load
