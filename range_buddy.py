"""Range Buddy — Full-screen field shot-test cockpit (port 8083).

Uses the lean normalized 3-table schema (`reloading_log` -> `range_sessions` ->
`shots`) plus a durable `chrono_capture_queue` staging inbox so incoming
chronograph readings can be reviewed, assigned to a load, or discarded.

Layout (high-contrast Instrument Blue dark theme, full screen):
- Row 1 (3 cards): Camera Control D-pad | Live Feed (2x tall) | Captured Image (2x tall)
- Env strip:       Temp (°F) | Altitude (ft) | Baro (inHg)
- Row 2:           Range Notes + Session Bar | Shot Record Entry Form + Shots
- Row 3 (3 panes): Cartridge rail | Loading Info grid (+ Columns) | Chrono Capture Buffer
"""

import re
from datetime import date
from nicegui import app, ui
from modules.db_config import ASSETS_DIR, DB_PATH, PHOTOS_DIR
from modules.db_store import (
    add_shot,
    clear_chrono_queue,
    create_range_session,
    delete_chrono_queue_items,
    delete_session,
    delete_shot,
    ensure_database,
    fetch_cartridges,
    fetch_chrono_queue,
    fetch_rows,
    fetch_sessions_for_log,
    fetch_shots_for_log,
    queue_chrono_shots,
    update_range_info,
)
from modules.markdown_export import build_joplin_report_md
from modules.range_entry_panel import build_photo_rel_path
from modules.report_dialog import build_report_dialog
from modules.theme import apply_theme

# =============================================================================
# STATIC ASSETS & TABLE COLUMNS
# =============================================================================

LIVE_PLACEHOLDER_URL = "/assets/sample1.jpg"
CAPTURED_PLACEHOLDER_URL = "/assets/sample2.png"

PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
app.add_static_files("/group_photos", str(PHOTOS_DIR))
app.add_static_files("/assets", str(ASSETS_DIR))

RANGE_PICKER_COLUMNS = [
    {"headerName": "Date", "field": "date_loaded", "width": 105, "sortable": True, "filter": True},
    {"headerName": "ID / Group", "field": "load_id", "width": 115, "sortable": True, "filter": True},
    {"headerName": "Cartridge", "field": "cartridge", "width": 95, "sortable": True, "filter": True},
    {"headerName": "Bullet Dia", "field": "bullet_diameter", "width": 95, "sortable": True, "filter": True},
    {"headerName": "Bullet Wt", "field": "bullet_weight", "width": 90, "sortable": True, "filter": True},
    {"headerName": "Bullet Type", "field": "bullet_type", "width": 130, "sortable": True, "filter": True},
    {"headerName": "Powder", "field": "powder_type", "width": 115, "sortable": True, "filter": True},
    {"headerName": "Powder Wt", "field": "powder_weight", "width": 100, "sortable": True, "filter": True},
    {
        "headerName": "Trips",
        "field": "session_count",
        "width": 66,
        "sortable": True,
        "cellStyle": {"textAlign": "center", "color": "#FFD700"},
    },
    {
        "headerName": "Shots",
        "field": "shot_count",
        "width": 68,
        "sortable": True,
        "cellStyle": {"textAlign": "center", "color": "#F4A5B5"},
    },
    {"headerName": "Avg Vel", "field": "average_velocity", "width": 88, "sortable": True, "filter": True},
    {"headerName": "Group (in)", "field": "group_size", "width": 92, "sortable": True, "filter": True},
]

# Default visible columns in Loading Info (hide Bullet Dia until toggled on)
DEFAULT_VISIBLE_PICKER_FIELDS = {
    col["field"] for col in RANGE_PICKER_COLUMNS if col["field"] != "bullet_diameter"
}

SHOT_TABLE_COLUMNS = [
    {"name": "shot_num", "label": "#", "field": "shot_num", "align": "right"},
    {"name": "fps", "label": "FPS", "field": "fps", "align": "right"},
    {"name": "ft_lbs", "label": "FT-LBS", "field": "ft_lbs", "align": "right"},
    {"name": "power_factor", "label": "PF", "field": "power_factor", "align": "right"},
    {"name": "actions", "label": "", "field": "actions", "align": "center"},
]

QUEUE_TABLE_COLUMNS = [
    {"name": "id", "label": "#", "field": "id", "align": "right"},
    {"name": "fps", "label": "FPS", "field": "fps", "align": "right", "sortable": True},
    {"name": "source", "label": "Source", "field": "source", "align": "left"},
    {"name": "time", "label": "Time", "field": "time", "align": "right"},
]

# =============================================================================
# PAGE ENTRY POINT
# =============================================================================


@ui.page("/")
def index():
    """Render the full-screen high-contrast Range Buddy cockpit."""
    apply_theme()
    ui.page_title("Range Buddy")

    ensure_database(DB_PATH)

    # Per-tab state (never module-global so multiple devices never collide)
    state = {
        "cartridge": "All",
        "log_id": None,
        "session_id": None,
        "row_map": {},
        "session_map": {},
        "pan_deg": 0,      # Gimbal stub readout (-90..+90 deg)
        "tilt_deg": 0,     # Gimbal stub readout (-45..+45 deg)
    }
    visible_picker_fields = set(DEFAULT_VISIBLE_PICKER_FIELDS)
    open_report = build_report_dialog()

    def build_picker_col_defs():
        """Build Loading Info AG Grid column definitions from visibility settings."""
        defs = [
            {
                "headerName": "Select",
                "field": "id",
                "width": 84,
                "editable": False,
                "checkboxSelection": True,
                "headerCheckboxSelection": False,
                "pinned": "left",
            }
        ]
        for col in RANGE_PICKER_COLUMNS:
            if col["field"] in visible_picker_fields:
                defs.append(col)
        return defs

    # =========================================================================
    # CAMERA & SENSOR HELPERS (STUBS READY FOR PI ZERO 2 W + BME280)
    # =========================================================================

    def move_gimbal(d_pan=0, d_tilt=0):
        """Adjust simulated gimbal pan/tilt readout (hook for future servos)."""
        state["pan_deg"] = max(-90, min(90, state["pan_deg"] + d_pan))
        state["tilt_deg"] = max(-45, min(45, state["tilt_deg"] + d_tilt))
        gimbal_label.set_text(
            f"Pan: {state['pan_deg']:+d}°  |  Tilt: {state['tilt_deg']:+d}° (stub)"
        )

    def center_gimbal():
        """Return simulated gimbal pan/tilt readout to home (0°, 0°)."""
        state["pan_deg"] = 0
        state["tilt_deg"] = 0
        gimbal_label.set_text("Pan: +0°  |  Tilt: +0° (stub)")
        ui.notify("Gimbal centered (stub — ready for Pi Zero 2 W)", timeout=1.2)

    def active_load():
        """Return the selected Load Data dict (`reloading_log`), or None."""
        return state["row_map"].get(state["log_id"])

    def active_session():
        """Return the selected Range Data dict (`range_sessions`), or None."""
        return state["session_map"].get(state["session_id"])

    def merged_active_record():
        """Merge selected Load Data with active Range Session for reports/exports."""
        load = active_load()
        if load is None:
            return None
        merged = dict(load)
        sess = active_session()
        if sess is not None:
            for key, val in sess.items():
                if key == "id":
                    merged["session_id"] = val
                elif key != "log_id":
                    merged[key] = val
        return merged

    def handle_open_capture():
        """Open photo picker to replace the Captured Image card for the active trip."""
        if active_load() is None:
            ui.notify("Select a load in the table below first!", type="warning")
            return
        upload_widget.reset()
        upload_dialog.open()

    async def handle_photo_upload(event):
        """Save uploaded target photo into group_photos/<cartridge>/<date>/..."""
        load = active_load()
        if load is None:
            ui.notify("Select a load first before capturing/replacing a photo!", type="warning")
            upload_dialog.close()
            return
        orig_name = event.file.name
        data = await event.file.read()
        photo_meta = merged_active_record() or load
        rel_path = build_photo_rel_path(photo_meta, orig_name)
        dest = PHOTOS_DIR / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

        rel_str = rel_path.as_posix()
        state["session_id"] = update_range_info(
            load["id"], {"group_photo": rel_str}, session_id=state["session_id"]
        )
        upload_dialog.close()
        ui.notify(f"Captured photo saved -> {rel_str}")
        refresh_all(preserve_selection=True, preserve_session=True)

    # =========================================================================
    # SESSION & DB SYNC HELPERS
    # =========================================================================

    def reload_sessions(preserve_session=True):
        """Load all range_sessions for the active load into the trip selector."""
        load = active_load()
        if load is None:
            state["session_map"] = {}
            state["session_id"] = None
            session_select.set_options({}, value=None)
            session_select.update()
            return

        sessions = fetch_sessions_for_log(load["id"])
        state["session_map"] = {sess["id"]: sess for sess in sessions}
        if not preserve_session or state["session_id"] not in state["session_map"]:
            state["session_id"] = sessions[0]["id"] if sessions else None

        options = {}
        for sess in sessions:
            label_parts = [
                f"Trip #{sess['id']}",
                sess.get("date_fired") or "undated",
                sess.get("weapon") or "",
                f"{sess.get('shot_count', 0)} shots",
            ]
            options[sess["id"]] = " | ".join(part for part in label_parts if part)
        session_select.set_options(options, value=state["session_id"])
        session_select.update()

    @ui.refreshable
    def render_captured_view():
        """Render active trip's target photo or the assets camera placeholder."""
        sess = active_session()
        photo_name = (sess.get("group_photo") or "").strip() if sess else ""
        src = (
            f"/group_photos/{photo_name}"
            if photo_name and (PHOTOS_DIR / photo_name).is_file()
            else CAPTURED_PLACEHOLDER_URL
        )
        ui.image(src).classes("w-full max-h-[420px] rounded").props("fit=contain")

    def update_captured_status():
        """Keep the Captured Image card footer label in sync with the active trip."""
        load = active_load()
        if load is None:
            captured_status.set_text("No load selected (placeholder)")
            return
        sess = active_session()
        photo_name = (sess.get("group_photo") or "").strip() if sess else ""
        if photo_name and (PHOTOS_DIR / photo_name).is_file():
            captured_status.set_text(photo_name)
        else:
            captured_status.set_text("No image saved yet (placeholder)")

    @ui.refreshable
    def render_shots_table():
        """Render individual chronograph shots for the active range session."""
        load = active_load()
        sess = active_session()
        if load is None:
            ui.label("Select a load below to view or log individual shots.").classes(
                "text-xs text-grey-4 italic"
            )
            return
        if sess is None:
            ui.label("No range trip yet — enter an FPS, import from Capture Buffer, or click + New Trip!").classes(
                "text-xs text-grey-4 italic"
            )
            return
        shots = fetch_shots_for_log(load["id"], session_id=sess["id"])
        if not shots:
            ui.label("No shots in this trip yet — enter FPS or assign captured shots below.").classes(
                "text-xs text-grey-4 italic"
            )
            return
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
            columns=SHOT_TABLE_COLUMNS,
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

    @ui.refreshable
    def render_cartridge_rail():
        """Render the high-contrast vertical Cartridge selector rail."""
        cartridges = ["All"] + fetch_cartridges(favorites_only=False)
        if state["cartridge"] not in cartridges:
            state["cartridge"] = "All"
        for cartridge in cartridges:
            is_active = cartridge == state["cartridge"]
            button = ui.button(
                cartridge,
                on_click=lambda c=cartridge: set_cartridge(c),
            ).props(
                f"dense no-caps align=left {'unelevated color=primary text-color=white' if is_active else 'flat text-color=grey-2'}"
            ).classes("w-full text-xs px-2")
            if is_active:
                button.classes("font-bold border border-rose-400/60")

    def reload_chrono_queue():
        """Refresh the durable Chronograph Capture Buffer table from SQLite."""
        items = fetch_chrono_queue()
        queue_rows = [
            {
                "id": item["id"],
                "fps": f"{item['fps']:g}",
                "fps_num": item["fps"],
                "source": item.get("source") or "manual",
                "time": (item.get("captured_at") or "")[-8:],
            }
            for item in items
        ]
        queue_table.rows = queue_rows
        queue_table.selected = []
        queue_table.update()
        queue_count_label.set_text(f"{len(queue_rows)} waiting")

    def populate_form_from_active():
        """Pre-populate Bench Notes, Range Notes, Entry Form, and Env Strip."""
        load = active_load()
        if load is None:
            active_banner.set_text("Active Load: none selected — check a row below.")
            bench_notes_label.set_text("Reloading Comments: —")
            comments_input.set_value("")
            for widget in form_widgets.values():
                widget.set_value("")
            return

        sess = active_session()
        trip_tag = f"Trip #{sess['id']}" if sess else "No trip yet"
        avg_v = (sess.get("average_velocity") if sess else "") or "—"
        sd_v = (sess.get("standard_deviation") if sess else "") or "—"
        es_v = (sess.get("extreme_spread") if sess else "") or "—"
        ke_v = (sess.get("muzzle_energy") if sess else "") or "—"
        pf_v = (sess.get("power_factor") if sess else "") or "—"
        active_banner.set_text(
            f"Load #{load['id']} ({trip_tag}) — {load.get('cartridge','')} {load.get('load_id','')} | "
            f"{load.get('bullet_weight','')}gr {load.get('bullet_type','')} | "
            f"{load.get('powder_weight','')}gr {load.get('powder_type','')}  "
            f"(AVG: {avg_v} | SD: {sd_v} | ES: {es_v} | FT-LBS: {ke_v} | PF: {pf_v})"
        )
        bench_note = (load.get("comments") or "").strip()
        bench_notes_label.set_text(f"Reloading Comments: {bench_note or '—'}")
        comments_input.set_value((sess.get("range_comments") if sess else "") or "")
        for col, widget in form_widgets.items():
            widget.set_value((sess.get(col) if sess else "") or "")
        if sess is not None:
            for col, widget in env_widgets.items():
                saved_val = (sess.get(col) or "").strip()
                if saved_val:
                    widget.set_value(saved_val)

    def refresh_all(preserve_selection=True, preserve_session=True, refresh_subwidgets=True):
        """Reload loads, active range sessions, photo, form, shots, and queue."""
        rows = fetch_rows(cartridge=state["cartridge"], favorites_only=False)
        state["row_map"] = {row["id"]: row for row in rows}
        if not preserve_selection or state["log_id"] not in state["row_map"]:
            state["log_id"] = None
        grid.options["rowData"] = rows
        grid.update()
        reload_sessions(preserve_session=preserve_session)
        if refresh_subwidgets:
            render_cartridge_rail.refresh()
            render_captured_view.refresh()
            render_shots_table.refresh()
        update_captured_status()
        populate_form_from_active()
        reload_chrono_queue()

    # =========================================================================
    # EVENT HANDLERS
    # =========================================================================

    def set_cartridge(cartridge):
        """Filter Loading Info grid by the selected vertical Cartridge button."""
        state["cartridge"] = cartridge
        refresh_all(preserve_selection=True, preserve_session=True)

    async def handle_selection_change():
        """Pre-populate cockpit and trips when a Load Data row is selected."""
        selected = await grid.get_selected_rows()
        new_log_id = selected[0]["id"] if selected else None
        changed_load = new_log_id != state["log_id"]
        state["log_id"] = new_log_id
        reload_sessions(preserve_session=not changed_load)
        render_captured_view.refresh()
        update_captured_status()
        populate_form_from_active()
        render_shots_table.refresh()

    def handle_session_change(event):
        """Switch between multiple range trips belonging to the same load."""
        if event.value == state["session_id"]:
            return
        state["session_id"] = event.value
        render_captured_view.refresh()
        update_captured_status()
        populate_form_from_active()
        render_shots_table.refresh()

    def handle_new_session():
        """Start a brand-new range trip linked to the currently selected load."""
        load = active_load()
        if load is None:
            ui.notify("Select a load in the table below first!", type="warning")
            return
        starter = {
            "date_fired": date.today().isoformat(),
            **{col: (w.value or "").strip() for col, w in env_widgets.items()},
        }
        new_sid = create_range_session(load["id"], starter)
        state["session_id"] = new_sid
        ui.notify(f"Started Trip #{new_sid} for Load #{load['id']}", type="positive")
        refresh_all(preserve_selection=True, preserve_session=True)

    def handle_delete_session():
        """Delete the active range trip (and its shots), preserving Load Data."""
        sess = active_session()
        if sess is None:
            ui.notify("No range trip selected to delete.", type="warning")
            return
        sid = sess["id"]
        delete_session(sid)
        state["session_id"] = None
        ui.notify(f"Deleted Trip #{sid} (Load Data preserved)")
        refresh_all(preserve_selection=True, preserve_session=False)

    def handle_save_record():
        """Save Range Notes, Shot Record Form, and Temp/Alt/Baro to `range_sessions`."""
        load = active_load()
        if load is None:
            ui.notify("Select a load in the table below first!", type="warning")
            return
        payload = {"range_comments": (comments_input.value or "").strip()}
        for col, widget in form_widgets.items():
            payload[col] = "" if widget.value is None else str(widget.value).strip()
        for col, widget in env_widgets.items():
            payload[col] = "" if widget.value is None else str(widget.value).strip()
        state["session_id"] = update_range_info(
            load["id"], payload, session_id=state["session_id"]
        )
        ui.notify(f"Saved Trip #{state['session_id']} for Load #{load['id']}", type="positive")
        refresh_all(preserve_selection=True, preserve_session=True)

    def handle_add_shot():
        """Log one FPS reading directly into the active range trip."""
        load = active_load()
        if load is None:
            ui.notify("Select a load first!", type="warning")
            return
        raw_fps = (fps_input.value or "").strip()
        try:
            fps_val = float(raw_fps)
            if fps_val <= 0:
                raise ValueError
        except ValueError:
            ui.notify("Enter a valid positive FPS number", type="warning")
            return
        state["session_id"] = add_shot(load["id"], fps_val, session_id=state["session_id"])
        fps_input.set_value("")
        ui.notify(f"Logged {fps_val:g} FPS on Trip #{state['session_id']} (stats updated)")
        refresh_all(preserve_selection=True, preserve_session=True)

    def handle_delete_shot(shot_id):
        """Delete one individual shot reading and refresh stats."""
        sess = active_session()
        if sess is None:
            return
        delete_shot(shot_id, session_id=sess["id"])
        ui.notify("Shot deleted (stats recalculated)")
        refresh_all(preserve_selection=True, preserve_session=True)

    def handle_queue_input():
        """Parse one or more FPS readings (comma/space/newline) into the capture buffer."""
        raw = (queue_input.value or "").strip()
        tokens = [t for t in re.split(r"[\s,;]+", raw) if t]
        fps_values = []
        for token in tokens:
            try:
                val = float(token)
                if val > 0:
                    fps_values.append(val)
            except ValueError:
                pass
        if not fps_values:
            ui.notify("Enter one or more positive FPS numbers (e.g., 1845 or 1840, 1852)", type="warning")
            return
        added = queue_chrono_shots(fps_values, source="manual")
        queue_input.set_value("")
        ui.notify(f"Queued {added} reading(s) in Capture Buffer")
        reload_chrono_queue()

    def handle_assign_queue_shots():
        """Move selected Capture Buffer shots into the active load/range trip."""
        load = active_load()
        if load is None:
            ui.notify("Select a load in Loading Info first!", type="warning")
            return
        selected = queue_table.selected or []
        if not selected:
            ui.notify("Check one or more shots in the Capture Buffer first!", type="warning")
            return
        ordered = sorted(selected, key=lambda item: item["id"])
        sid = state["session_id"]
        for item in ordered:
            sid = add_shot(load["id"], item["fps_num"], session_id=sid)
        state["session_id"] = sid
        delete_chrono_queue_items([item["id"] for item in ordered])
        ui.notify(
            f"Added {len(ordered)} captured shot(s) to Load #{load['id']} (Trip #{sid})",
            type="positive",
        )
        refresh_all(preserve_selection=True, preserve_session=True)

    def handle_remove_queue_shots():
        """Remove selected (used or erroneous) readings from the Capture Buffer."""
        selected = queue_table.selected or []
        if not selected:
            ui.notify("Check one or more shots to remove!", type="warning")
            return
        ids = [item["id"] for item in selected]
        delete_chrono_queue_items(ids)
        ui.notify(f"Removed {len(ids)} shot(s) from Capture Buffer")
        reload_chrono_queue()

    def handle_clear_queue():
        """Clear every pending reading in the Capture Buffer."""
        clear_chrono_queue()
        ui.notify("Capture Buffer cleared")
        reload_chrono_queue()

    def handle_view_report():
        """Open the Joplin-style Load Report popup for the active load/trip."""
        merged = merged_active_record()
        if merged is None:
            ui.notify("Select a load in the table below first!", type="warning")
            return
        open_report([merged])

    def handle_export_md():
        """Export the active load and range trip as a Joplin-ready Markdown file."""
        merged = merged_active_record()
        if merged is None:
            ui.notify("Select a load in the table below first!", type="warning")
            return
        sess_id = state["session_id"]
        shots = fetch_shots_for_log(merged["id"], session_id=sess_id) if sess_id else []
        tag = merged.get("load_id") or f"load_{merged['id']}"
        filename = f"range_report_{tag}_trip_{sess_id or 0}.md".replace(" ", "_")
        ui.download(build_joplin_report_md([(merged, shots)]), filename=filename)
        ui.notify(f"Exported {filename}")

    # =========================================================================
    # DIALOGS (PHOTO CAPTURE & COLUMN VISIBILITY SETTINGS)
    # =========================================================================

    with ui.dialog() as upload_dialog:
        with ui.card().classes("w-96 max-w-full gap-3"):
            ui.label("Capture / Replace Target Photo").classes("text-lg font-medium")
            ui.label(
                "Saves to group_photos/<cartridge>/<date>/<id>_<load_id>.jpg"
            ).classes("text-xs text-grey-4")
            upload_widget = ui.upload(
                on_upload=handle_photo_upload,
                auto_upload=True,
                max_files=1,
            ).props('accept="image/*"').classes("w-full")
            with ui.row().classes("w-full justify-end"):
                ui.button("Close", on_click=upload_dialog.close).props("flat")

    picker_checkboxes = {}
    with ui.dialog() as columns_dialog:
        with ui.card().classes("w-96 max-w-[95vw] gap-3"):
            ui.label("Loading Info Columns").classes("text-lg font-medium")
            with ui.grid(columns=2).classes("w-full gap-1"):
                for col in RANGE_PICKER_COLUMNS:
                    field = col["field"]
                    picker_checkboxes[field] = ui.checkbox(
                        col["headerName"], value=(field in visible_picker_fields)
                    )
            with ui.row().classes("w-full justify-between pt-2"):
                def _select_all_picker():
                    for cb in picker_checkboxes.values():
                        cb.set_value(True)

                ui.button("Show All", on_click=_select_all_picker).props("dense flat")
                with ui.row().classes("gap-2"):
                    ui.button("Cancel", on_click=columns_dialog.close).props("dense flat")

                    def _apply_picker_cols():
                        visible_picker_fields.clear()
                        for field, cb in picker_checkboxes.items():
                            if cb.value:
                                visible_picker_fields.add(field)
                        grid.options["columnDefs"] = build_picker_col_defs()
                        grid.update()
                        columns_dialog.close()
                        ui.notify(f"Showing {len(visible_picker_fields)} column(s)")

                    ui.button("Apply", on_click=_apply_picker_cols).props(
                        "dense unelevated color=primary text-color=white"
                    )

    # =========================================================================
    # FULL-SCREEN LAYOUT
    # =========================================================================

    with ui.column().classes("w-full gap-2 p-2"):
        # Header
        with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
            with ui.row().classes("items-center gap-2"):
                ui.label("Range Buddy").classes("text-xl font-medium")
                ui.chip("Hardware Stubs: Gimbal / Live Cam / Sensors", icon="sensors").props(
                    "dense outline color=amber"
                )
            with ui.row().classes("items-center gap-2"):
                ui.button("View Report", icon="assignment", on_click=handle_view_report).props(
                    "dense outline color=grey-2"
                )
                ui.button("Export .md", icon="description", on_click=handle_export_md).props(
                    "dense outline color=grey-2"
                )

        # Row 1: Three Cards — Camera Control | Live Feed | Captured Image (centered, image-fitted)
        with ui.row().classes("w-full justify-center items-stretch gap-4 flex-wrap"):
            # Card 1: Camera Control D-pad (tactile rounded-square buttons, dead-center Capture)
            with ui.card().classes("w-full md:w-64 shrink-0 items-center justify-between p-2 gap-1"):
                ui.label("Camera Control").classes("text-base font-medium")
                ui.separator()
                dpad_props = "unelevated size=md color=grey-9 text-color=grey-1"
                dpad_classes = "w-12 h-12 rounded-lg border border-grey-6"
                with ui.grid(columns=3).classes("gap-2 items-center justify-items-center my-auto"):
                    ui.label("")
                    ui.button(icon="keyboard_arrow_up", on_click=lambda: move_gimbal(d_tilt=5)).props(
                        dpad_props
                    ).classes(dpad_classes).tooltip("Tilt Up")
                    ui.label("")

                    ui.button(icon="keyboard_arrow_left", on_click=lambda: move_gimbal(d_pan=-5)).props(
                        dpad_props
                    ).classes(dpad_classes).tooltip("Pan Left")
                    ui.button("Capture", icon="camera_alt", on_click=handle_open_capture).props(
                        "stack unelevated color=primary text-color=white no-caps"
                    ).classes("w-20 h-16 font-medium border border-rose-400/60")
                    ui.button(icon="keyboard_arrow_right", on_click=lambda: move_gimbal(d_pan=5)).props(
                        dpad_props
                    ).classes(dpad_classes).tooltip("Pan Right")

                    ui.label("")
                    ui.button(icon="keyboard_arrow_down", on_click=lambda: move_gimbal(d_tilt=-5)).props(
                        dpad_props
                    ).classes(dpad_classes).tooltip("Tilt Down")
                    ui.label("")
                ui.separator()
                with ui.row().classes("w-full items-center justify-between"):
                    gimbal_label = ui.label("Pan: +0°  |  Tilt: +0° (stub)").classes("text-xs text-grey-4")
                    ui.button("Center", on_click=center_gimbal).props("dense outline size=sm color=grey-2")

            # Card 2: Live Feed (sized cleanly to hug image like main.py)
            with ui.card().classes("w-[560px] max-w-full items-center justify-between p-2 gap-1"):
                ui.label("Live Feed").classes("text-base font-medium")
                ui.separator()
                ui.image(LIVE_PLACEHOLDER_URL).classes(
                    "w-full max-h-[420px] rounded"
                ).props("fit=contain")
                ui.separator()
                with ui.row().classes("w-full justify-between items-center"):
                    ui.switch("Enable Live Feed").props("dense").disable()
                    ui.label("Status: Waiting for Pi Zero 2 W").classes("text-xs text-grey-4")

            # Card 3: Captured Image (sized cleanly to hug image like main.py)
            with ui.card().classes("w-[560px] max-w-full items-center justify-between p-2 gap-1"):
                ui.label("Captured Image").classes("text-base font-medium")
                ui.separator()
                render_captured_view()
                ui.separator()
                with ui.row().classes("w-full justify-between items-center gap-2"):
                    captured_status = ui.label("No load selected").classes("text-xs text-grey-4 truncate flex-1")
                    ui.button("Replace Photo", icon="add_a_photo", on_click=handle_open_capture).props(
                        "dense outline size=sm color=grey-2"
                    )

        # Environment Sensor Strip (compact)
        with ui.card().classes("w-full py-1 px-3"):
            with ui.row().classes("w-full items-center justify-between gap-3 flex-wrap"):
                ui.label("Range Environment (manual now — ready for BME280 sensor)").classes(
                    "text-xs text-grey-4"
                )
                with ui.row().classes("items-center gap-2 flex-wrap"):
                    env_widgets = {
                        "temp": ui.input(label="Temp (°F)").classes("w-28").props("dense outlined"),
                        "altitude": ui.input(label="Altitude (ft)").classes("w-32").props("dense outlined"),
                        "bp": ui.input(label="Baro (inHg)").classes("w-32").props("dense outlined"),
                    }

        # Row 2: Range Notes (left) | Session Bar + Shot Record Entry Form + Shots (right)
        with ui.card().classes("w-full p-2 gap-1"):
            with ui.row().classes("w-full items-center justify-between gap-2 flex-wrap"):
                with ui.column().classes("gap-0"):
                    active_banner = ui.label("Active Load: none selected — check a row below.").classes(
                        "text-xs text-rose-300 font-medium"
                    )
                    bench_notes_label = ui.label("Reloading Comments: —").classes(
                        "text-xs text-grey-4 italic"
                    )
                with ui.row().classes("items-center gap-2 flex-wrap"):
                    session_select = ui.select(
                        options={},
                        label="Range Trip",
                        on_change=handle_session_change,
                    ).classes("w-64 max-w-full").props("dense outlined")
                    ui.button("+ New Trip", icon="add", on_click=handle_new_session).props(
                        "dense outline size=sm color=positive"
                    )
                    ui.button(icon="delete_outline", on_click=handle_delete_session).props(
                        "dense flat round size=sm color=negative"
                    ).tooltip("Delete active trip (keeps Load Data)")

            ui.separator()
            with ui.row().classes("w-full items-stretch gap-3 flex-wrap md:flex-nowrap"):
                with ui.column().classes("w-full md:w-1/3 gap-1"):
                    ui.label("Range Notes").classes("text-xs font-medium text-grey-2")
                    comments_input = (
                        ui.textarea(placeholder="Range notes, brass signs, wind, lube performance...")
                        .classes("w-full flex-1")
                        .props("dense outlined rows=3")
                    )

                with ui.column().classes("flex-1 min-w-[280px] gap-1"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label("Shot Record Entry Form").classes("text-xs font-medium text-grey-2")
                        ui.button("Save Record", icon="save", on_click=handle_save_record).props(
                            "dense size=sm unelevated color=primary text-color=white"
                        )
                    with ui.row().classes("w-full gap-2 flex-wrap items-end"):
                        form_widgets = {
                            "date_fired": ui.date_input(label="Date Fired", value="").classes("w-36").props("dense outlined"),
                            "weapon": ui.input(label="Weapon").classes("w-40").props("dense outlined"),
                            "ballistic_coeff": ui.input(label="BC").classes("w-20").props("dense outlined"),
                            "true_mv": ui.input(label="TrueMV").classes("w-24").props("dense outlined"),
                            "group_size": ui.input(label="Group (in)").classes("w-24").props("dense outlined"),
                        }
                        fps_input = ui.input(label="Shot FPS (Enter)").classes("w-36").props("dense outlined")
                        fps_input.on("keydown.enter", handle_add_shot)
                        ui.button("+ Add Shot", on_click=handle_add_shot).props(
                            "dense outline size=sm color=grey-2"
                        ).classes("mb-1")
                    with ui.column().classes("w-full pt-1"):
                        render_shots_table()

        # Row 3: 3 panes — Cartridge Rail | Loading Info Grid | Chrono Capture Buffer
        with ui.card().classes("w-full p-2 gap-1"):
            with ui.row().classes("w-full items-stretch gap-3 flex-wrap lg:flex-nowrap"):
                # Left: Cartridge Rail
                with ui.column().classes("w-full lg:w-32 shrink-0 gap-1 border-r border-grey-8 pr-2"):
                    ui.label("Cartridge").classes(
                        "text-xs font-medium text-grey-2 pb-1 border-b border-grey-8 w-full"
                    )
                    with ui.column().classes("w-full gap-1 max-h-[45vh] overflow-y-auto"):
                        render_cartridge_rail()

                # Center: Loading Info AG Grid (+ Columns button)
                with ui.column().classes("flex-[1.35] min-w-[300px] gap-1"):
                    with ui.row().classes("w-full items-center justify-between gap-2"):
                        ui.label("Loading Info (check a row to view/add trips)").classes(
                            "text-xs text-grey-3"
                        )
                        ui.button("Columns", icon="view_column", on_click=columns_dialog.open).props(
                            "dense outline size=sm color=grey-2"
                        )
                    grid = ui.aggrid(
                        {
                            "columnDefs": build_picker_col_defs(),
                            "rowData": [],
                            ":getRowId": "params => String(params.data.id)",
                            "rowSelection": "single",
                            "autoSizeStrategy": {
                                "type": "fitCellContents",
                                "skipHeader": False,
                            },
                        }
                    ).classes("w-full h-[45vh] min-h-[315px] max-h-[455px]")
                    grid.on("selectionChanged", handle_selection_change)

                # Right: Chronograph Capture Buffer (durable SQLite staging inbox)
                with ui.column().classes("flex-1 min-w-[280px] gap-1 border-l border-grey-8 pl-3"):
                    with ui.row().classes("w-full items-center justify-between gap-2"):
                        ui.label("Chrono Capture Buffer").classes("text-xs font-medium text-grey-2")
                        queue_count_label = ui.label("0 waiting").classes("text-xs text-rose-300")
                    with ui.row().classes("w-full items-center gap-2 flex-nowrap"):
                        queue_input = (
                            ui.input(label="Paste / enter FPS (e.g. 1840, 1852)")
                            .classes("flex-1")
                            .props("dense outlined")
                        )
                        queue_input.on("keydown.enter", handle_queue_input)
                        ui.button("+ Queue", on_click=handle_queue_input).props("dense outline size=sm color=grey-2")
                    queue_table = ui.table(
                        columns=QUEUE_TABLE_COLUMNS,
                        rows=[],
                        row_key="id",
                        selection="multiple",
                        pagination=0,
                        pagination_controls=False,
                    ).classes("w-full max-h-[28vh] overflow-y-auto").props("dense flat bordered")
                    with ui.row().classes("w-full items-center justify-between gap-2 flex-wrap mt-auto"):
                        ui.button(
                            "Add Selected to Load",
                            icon="arrow_upward",
                            on_click=handle_assign_queue_shots,
                        ).props("dense size=sm unelevated color=primary text-color=white")
                        with ui.row().classes("gap-1"):
                            ui.button(
                                "Remove Selected",
                                icon="delete_outline",
                                on_click=handle_remove_queue_shots,
                            ).props("dense outline size=sm color=negative")
                            ui.button("Clear", on_click=handle_clear_queue).props("dense flat size=sm color=grey-3")

    refresh_all(preserve_selection=False, preserve_session=False, refresh_subwidgets=False)


if __name__ == "__main__":
    try:
        ui.run(
            title="Range Buddy",
            host="0.0.0.0",
            port=8083,
            reload=False,
            show=False,
        )
    except KeyboardInterrupt:
        print("\nRange Buddy stopped (Ctrl+C).")
