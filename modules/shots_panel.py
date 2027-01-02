"""Multi-trip audit & cleanup panel for Database Buddy's View All tab.

Displays ALL `range_sessions` linked to the checked batch row as clean,
centered Trip Cards so you can visually audit every range visit side-by-side
and delete accidental shots or entire mistaken trips. Adding or editing trips
and shots stays in Range Notes (Database Buddy) or Range Buddy.
"""

from nicegui import ui
from modules.db_store import (
    delete_session,
    delete_shot,
    fetch_rows,
    fetch_sessions_for_log,
    fetch_shots_for_log,
)

# =============================================================================
# MULTI-TRIP AUDIT PANEL BUILDER
# =============================================================================


def build_shots_panel(state, on_saved):
    """Build the multi-trip visual audit card; return (refresh_panel, select_load)."""
    active = {"log_id": None}

    def handle_delete_trip(session_id):
        """Delete an entire mistaken range trip (and its shots), keeping Load Data."""
        delete_session(session_id)
        # Notify BEFORE on_saved() tears down the card holding this button.
        ui.notify(f"Deleted Range Trip #{session_id} (Load Data preserved)")
        on_saved()

    def handle_delete_shot(shot_id, session_id):
        """Delete one erroneous shot reading and recalculate live stats."""
        delete_shot(shot_id, active["log_id"], session_id=session_id)
        ui.notify(f"Deleted shot from Trip #{session_id} (stats updated)")
        on_saved()

    @ui.refreshable
    def render_trips():
        """Redraw the 2-line load header and centered Range Trip cards."""
        log_id = active["log_id"]
        if log_id is None:
            title_label.set_text("Check a row in View All above to audit its range trips & shots.")
            subtitle_label.set_text("Add or edit trips in Range Notes; delete oopsies here.")
            ui.label("No load selected.").classes("text-xs text-grey-5 italic mx-auto py-2")
            return

        rows = fetch_rows(cartridge=state["cartridge"], favorites_only=False)
        row = next((r for r in rows if r["id"] == log_id), None)
        if row is None:
            active["log_id"] = None
            title_label.set_text("Check a row in View All above to audit its range trips & shots.")
            subtitle_label.set_text("Add or edit trips in Range Notes; delete oopsies here.")
            ui.label("No load selected.").classes("text-xs text-grey-5 italic mx-auto py-2")
            return

        load_parts = [
            f"Load #{row['id']}",
            row.get("load_id") or "",
            row.get("cartridge") or "",
            f"{row.get('bullet_weight', '')}gr {row.get('bullet_type', '')}".strip()
            if row.get("bullet_weight") or row.get("bullet_type")
            else "",
            f"{row.get('powder_weight', '')}gr {row.get('powder_type', '')}".strip()
            if row.get("powder_weight") or row.get("powder_type")
            else "",
        ]
        title_label.set_text(" — ".join(p for p in load_parts if p))

        sessions = fetch_sessions_for_log(log_id)
        if not sessions:
            subtitle_label.set_text("0 Range Trips recorded — add trips & shots in the Range Notes tab.")
            ui.label("No range trips logged for this batch yet.").classes(
                "text-xs text-grey-5 italic mx-auto py-2"
            )
            return

        total_shots = sum(sess.get("shot_count", 0) for sess in sessions)
        subtitle_label.set_text(
            f"{len(sessions)} Range Trip(s)  |  {total_shots} Total Shot(s)  —  "
            "Add/edit in Range Notes; delete oopsies below."
        )

        shot_columns = [
            {"name": "shot_num", "label": "Shot #", "field": "shot_num", "align": "right"},
            {"name": "fps", "label": "FPS", "field": "fps", "align": "right"},
            {"name": "ft_lbs", "label": "FT-LBS", "field": "ft_lbs", "align": "right"},
            {"name": "power_factor", "label": "PF", "field": "power_factor", "align": "right"},
            {"name": "actions", "label": "Del", "field": "actions", "align": "center"},
        ]

        # Centered responsive wrap of compact Range Trip cards
        with ui.row().classes("w-full justify-center items-start gap-4 flex-wrap pt-1"):
            for sess in sessions:
                sid = sess["id"]
                shots = fetch_shots_for_log(log_id, session_id=sid)

                with ui.card().classes(
                    "min-w-[420px] max-w-[550px] flex-1 p-4 gap-3 items-center border border-grey-8"
                ):
                    # Line 1: Trip identity + Delete Trip button
                    trip_meta = " | ".join(
                        part
                        for part in (
                            f"Trip #{sid}",
                            sess.get("date_fired") or "Undated",
                            sess.get("weapon") or "",
                        )
                        if part
                    )
                    with ui.row().classes("w-full items-center justify-between gap-2"):
                        ui.label(trip_meta).classes("text-base font-medium text-rose-300")
                        ui.button(
                            icon="delete_outline",
                            on_click=lambda sid=sid: handle_delete_trip(sid),
                        ).props("dense flat round size=md color=negative").tooltip(
                            f"Delete Trip #{sid} & its shots"
                        )

                    # Line 2: Live velocity / group / temp summary (centered above shots)
                    stat_parts = [
                        f"AVG: {sess.get('average_velocity') or '—'}",
                        f"SD: {sess.get('standard_deviation') or '—'}",
                        f"ES: {sess.get('extreme_spread') or '—'}",
                    ]
                    if sess.get("group_size"):
                        stat_parts.append(f"Group: {sess['group_size']}")
                    if sess.get("temp"):
                        stat_parts.append(f"Temp: {sess['temp']}")
                    ui.label("  |  ".join(stat_parts)).classes(
                        "text-sm text-grey-2 text-center w-full pb-2 border-b border-grey-8"
                    )

                    # Centered adaptive shots table directly under the 2-line description
                    if shots:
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
                            columns=shot_columns,
                            rows=table_rows,
                            row_key="id",
                            pagination=0,
                            pagination_controls=False,
                        ).classes("w-auto max-w-full mx-auto text-sm").props("flat bordered")
                        shots_table.add_slot(
                            "body-cell-actions",
                            """
                            <q-td :props="props" class="text-center">
                                <q-btn dense flat round size="sm" color="negative" icon="delete"
                                       @click="$parent.$emit('delete_shot', props.row.id)" />
                            </q-td>
                            """,
                        )
                        shots_table.on(
                            "delete_shot",
                            lambda e, sid=sid: handle_delete_shot(e.args, sid),
                        )
                    else:
                        ui.label("No shots recorded on this trip.").classes(
                            "text-sm text-grey-5 italic py-2"
                        )

                    if sess.get("range_comments"):
                        ui.label(f"Notes: {sess['range_comments']}").classes(
                            "text-sm text-grey-3 text-center w-full pt-1"
                        )

    def select_load(log_id):
        """Point this audit panel at a specific `reloading_log` row ID."""
        active["log_id"] = log_id
        render_trips.refresh()

    with ui.card().classes("w-full mt-2 gap-3"):
        with ui.column().classes("w-full items-center gap-1"):
            title_label = ui.label(
                "Check a row in View All above to audit its range trips & shots."
            ).classes("text-base text-rose-300 font-medium text-center")
            subtitle_label = ui.label(
                "Add or edit trips in Range Notes; delete oopsies here."
            ).classes("text-sm text-grey-3 text-center")

        with ui.column().classes("w-full"):
            render_trips()

    return render_trips.refresh, select_load
