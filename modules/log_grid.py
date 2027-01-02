"""Reusable SQLite AgGrid view with a left Cartridge rail & column picker.

Shared across Reloading Buddy (BENCH_COLUMNS / Pet Loads), Database Buddy
(Bench Log, Range Notes, View All, Pet Loads), and matching Range Buddy's
vertical Cartridge sidebar + high-contrast theme.
"""

from nicegui import ui
from modules.db_config import COMPUTED_RANGE_COLUMNS
from modules.db_store import (
    add_blank_row,
    delete_rows,
    fetch_cartridges,
    fetch_rows,
    fetch_stats,
    set_favorite,
    update_cell,
)
from modules.markdown_export import rows_to_markdown
from modules.report_dialog import build_report_dialog

# =============================================================================
# GRID VIEW BUILDER
# =============================================================================


def build_grid_view(
    columns,
    favorites_only,
    state,
    on_global_refresh,
    show_report=True,
    show_export=True,
    show_column_picker=False,
    on_selection_change=None,
):
    """Build stats bar, left Cartridge rail, editable AgGrid, and dialogs."""
    all_fields = ["session_count", "shot_count", "is_favorite"] + [
        field for field, _label, _width in columns
    ]
    visible_fields = set(all_fields)

    def build_column_defs():
        """Translate visible column settings into AgGrid column definitions."""
        defs = [
            {
                "headerName": "ID",
                "field": "id",
                "width": 75,
                "editable": False,
                "checkboxSelection": True,
                "headerCheckboxSelection": True,
                "pinned": "left",
            },
        ]
        if "session_count" in visible_fields:
            defs.append(
                {
                    "headerName": "Trips",
                    "field": "session_count",
                    "width": 68,
                    "editable": False,
                    "sortable": True,
                    "pinned": "left",
                    "cellStyle": {"textAlign": "center", "color": "#FFD700"},
                }
            )
        if "shot_count" in visible_fields:
            defs.append(
                {
                    "headerName": "Shots",
                    "field": "shot_count",
                    "width": 68,
                    "editable": False,
                    "sortable": True,
                    "pinned": "left",
                    "cellStyle": {"textAlign": "center", "color": "#F4A5B5"},
                }
            )
        if "is_favorite" in visible_fields:
            defs.append(
                {
                    "headerName": "Fav",
                    "field": "is_favorite",
                    "width": 64,
                    "editable": True,
                    "cellDataType": "boolean",
                    "pinned": "left",
                    "cellStyle": {"textAlign": "center"},
                }
            )
        for field, label, width in columns:
            if field not in visible_fields:
                continue
            if field in ("comments", "range_comments"):
                defs.append(
                    {
                        "headerName": f"{label} (tap)",
                        "field": field,
                        "flex": 1,
                        "minWidth": 160,
                        # Single-tap opens the full-text View/Edit dialog instead of
                        # unreliable hover tooltips on touch devices (Android/tablet).
                        "editable": False,
                        "sortable": True,
                        "filter": True,
                        "resizable": True,
                        "cellStyle": {"cursor": "pointer"},
                    }
                )
            elif field == "load_id":
                defs.append(
                    {
                        "headerName": label,
                        "field": field,
                        "width": 115,
                        "maxWidth": 140,
                        "editable": True,
                        "sortable": True,
                        "filter": True,
                        "resizable": True,
                        "tooltipField": "load_id",
                    }
                )
            else:
                is_computed = field in COMPUTED_RANGE_COLUMNS
                defs.append(
                    {
                        "headerName": label,
                        "field": field,
                        "width": width,
                        "minWidth": 60,
                        # Computed stats come live from `shots` + `bullet_weight`
                        "editable": not is_computed,
                        "sortable": True,
                        "filter": True,
                        "resizable": True,
                    }
                )
        return defs

    def current_auto_size_cols():
        """Return currently visible non-flex columns for AG Grid auto-sizing."""
        return [
            "id",
            *[f for f in ("session_count", "shot_count", "is_favorite") if f in visible_fields],
            *[
                field
                for field, _label, _width in columns
                if field in visible_fields and field not in ("comments", "range_comments", "load_id")
            ],
        ]

    # Column visibility settings dialog (enabled on View All and optional elsewhere)
    column_dialog = None
    column_checkboxes = {}
    if show_column_picker:
        with ui.dialog() as column_dialog:
            with ui.card().classes("w-[540px] max-w-[95vw] max-h-[85vh] overflow-y-auto gap-3"):
                ui.label("Column Visibility Settings").classes("text-lg font-medium")
                ui.label("Toggle which columns appear in this table.").classes("text-xs text-grey-5")
                with ui.grid(columns=2).classes("w-full gap-1"):
                    for field, label in [
                        ("session_count", "Trips"),
                        ("shot_count", "Shots"),
                        ("is_favorite", "Fav"),
                        *[(f, lbl) for f, lbl, _w in columns],
                    ]:
                        column_checkboxes[field] = ui.checkbox(label, value=True)
                with ui.row().classes("w-full items-center justify-between gap-2 pt-2"):
                    with ui.row().classes("gap-1"):
                        def _set_all_cols(checked):
                            for cb in column_checkboxes.values():
                                cb.set_value(checked)

                        ui.button("Select All", on_click=lambda: _set_all_cols(True)).props("dense flat")
                        ui.button("Clear All", on_click=lambda: _set_all_cols(False)).props("dense flat")
                    with ui.row().classes("gap-2"):
                        ui.button("Cancel", on_click=column_dialog.close).props("dense flat")

                        def _apply_columns():
                            visible_fields.clear()
                            for field, cb in column_checkboxes.items():
                                if cb.value:
                                    visible_fields.add(field)
                            grid.options["columnDefs"] = build_column_defs()
                            grid.options["autoSizeStrategy"]["colIds"] = current_auto_size_cols()
                            grid.update()
                            column_dialog.close()
                            ui.notify(f"Showing {len(visible_fields)} column(s)")

                        ui.button("Apply", on_click=_apply_columns).props(
                            "dense unelevated color=primary text-color=white"
                        )

    actions_dialog = None
    export_markdown_button = None
    if show_export:
        # Actions dialog opened by the universal three-dots (⋮) button
        with ui.dialog() as actions_dialog:
            with ui.card().classes("w-80 max-w-full gap-3"):
                ui.label("Export").classes("text-lg font-medium")
                export_markdown_button = ui.button(
                    "Export Markdown (Joplin)", icon="description"
                ).classes("w-full").props("outline color=grey-2")
                with ui.row().classes("w-full justify-end"):
                    ui.button("Close", on_click=actions_dialog.close).props("flat")

    with ui.row().classes("w-full items-center justify-between gap-2 mb-2 flex-wrap"):
        stats_label = ui.label("").classes("text-sm text-grey-4")
        with ui.row().classes("items-center gap-2 flex-wrap"):
            unstar_button = (
                ui.button("Unstar Selected").props("dense outline color=amber")
                if favorites_only
                else None
            )
            report_button = (
                ui.button("View Report", icon="assignment").props("dense outline color=grey-2")
                if show_report
                else None
            )
            if show_column_picker and column_dialog is not None:
                ui.button("Columns", icon="view_column", on_click=column_dialog.open).props(
                    "dense outline color=grey-3"
                )
            add_row_button = ui.button("Add Row").props("dense outline color=grey-3")
            delete_button = (
                None
                if favorites_only
                else ui.button("Delete Selected").props("dense outline color=negative")
            )
            refresh_button = ui.button(icon="refresh").props("dense flat round color=grey-2").tooltip("Refresh")
            menu_button = (
                ui.button(icon="more_vert", on_click=actions_dialog.open)
                .props("dense flat round color=grey-2")
                .tooltip("Export")
                if show_export
                else None
            )

    # Tap-friendly full-text Notes viewer/editor dialog (replaces hover tooltips
    # on touchscreens like Android tablets).
    comment_target = {"row_id": None, "field": "comments", "session_id": None}
    with ui.dialog() as comment_dialog:
        with ui.card().classes("w-[520px] max-w-[95vw] gap-3"):
            comment_title = ui.label("Comment").classes("text-lg font-medium")
            comment_meta = ui.label("").classes("text-xs text-grey-5")
            comment_input = (
                ui.textarea(label="Notes", placeholder="No notes yet...")
                .classes("w-full")
                .props("outlined autogrow rows=4")
            )
            with ui.row().classes("w-full justify-end gap-2"):
                ui.button("Close", on_click=comment_dialog.close).props("flat")
                comment_save_button = ui.button("Save", icon="save").props(
                    "unelevated color=primary text-color=white"
                )

    def set_cartridge(cartridge):
        """Switch the active left-rail Cartridge filter across all linked views."""
        state["cartridge"] = cartridge
        on_global_refresh()

    @ui.refreshable
    def render_cartridge_rail():
        """Render the vertical thumb-friendly Cartridge selector rail."""
        cartridges = ["All"] + fetch_cartridges(favorites_only=False)
        if state["cartridge"] not in cartridges:
            state["cartridge"] = "All"
        for cartridge in cartridges:
            is_active = cartridge == state["cartridge"]
            button = ui.button(
                cartridge,
                on_click=lambda cartridge=cartridge: set_cartridge(cartridge),
            ).props(
                f"dense no-caps align=left {'unelevated color=primary text-color=white' if is_active else 'flat text-color=grey-2'}"
            ).classes("w-full px-2 text-xs")
            if is_active:
                button.classes("font-bold border border-rose-400/60")

    # Main 2-column layout matching Range Buddy: left Cartridge rail | right AG Grid
    with ui.row().classes("w-full items-stretch gap-3 flex-wrap md:flex-nowrap"):
        with ui.column().classes("w-full md:w-36 shrink-0 gap-1 border-r border-grey-8 pr-2"):
            ui.label("Cartridge").classes(
                "text-sm font-medium text-grey-2 pb-1 border-b border-grey-8 w-full"
            )
            with ui.column().classes("w-full gap-1 max-h-[60vh] overflow-y-auto"):
                render_cartridge_rail()

        with ui.column().classes("flex-1 min-w-[280px] gap-0"):
            grid = ui.aggrid(
                {
                    "columnDefs": build_column_defs(),
                    "rowData": [],
                    ":getRowId": "params => String(params.data.id)",
                    "rowSelection": "multiple",
                    "stopEditingWhenCellsLoseFocus": True,
                    "autoSizeStrategy": {
                        "type": "fitCellContents",
                        "skipHeader": False,
                        "colIds": current_auto_size_cols(),
                    },
                }
            ).classes("w-full h-[60vh]")

    def refresh(rebuild_tabs=True):
        """Reload rows, summary counts, and left Cartridge rail from SQLite."""
        cartridge = state["cartridge"]
        rows = fetch_rows(cartridge=cartridge, favorites_only=favorites_only)
        batches, total_rounds, powders, favs = fetch_stats(
            cartridge=cartridge, favorites_only=favorites_only
        )
        stats_label.set_text(
            f"[{cartridge}]  Rows: {batches}  |  Rounds: {total_rounds:,}  |  "
            f"Powders: {powders}  |  Favorites: {favs}"
        )
        grid.options["rowData"] = rows
        grid.update()
        if rebuild_tabs:
            render_cartridge_rail.refresh()

    def handle_cell_edit(event):
        """Persist a single inline cell edit and refresh all synced tabs."""
        args = event.args
        data = args["data"]
        row_id = data["id"]
        field = args["colId"]
        new_value = args.get("newValue", "")
        update_cell(row_id, field, new_value, session_id=data.get("session_id"))
        ui.notify(f"Saved {field} (row #{row_id})", timeout=1.2)
        on_global_refresh()

    def handle_cell_click(event):
        """Open the tap-friendly notes dialog when Bench/Range Notes is tapped."""
        args = event.args or {}
        field = args.get("colId")
        if field not in ("comments", "range_comments"):
            return
        data = args.get("data") or {}
        row_id = data.get("id")
        if row_id is None:
            return
        comment_target["row_id"] = row_id
        comment_target["field"] = field
        comment_target["session_id"] = data.get("session_id")
        label = "Range Notes" if field == "range_comments" else "Bench Notes"
        comment_title.set_text(f"{label} — Row #{row_id}")
        meta_parts = [
            data.get("cartridge") or "",
            data.get("load_id") or "",
            f"{data['bullet_weight']}gr" if data.get("bullet_weight") else "",
            f"{data['powder_weight']}gr {data.get('powder_type', '')}".strip(),
        ]
        comment_meta.set_text(" | ".join(part for part in meta_parts if part))
        comment_input.set_value(data.get(field) or "")
        comment_dialog.open()

    def handle_save_comment():
        """Save edited Bench or Range notes from the dialog back to SQLite."""
        row_id = comment_target["row_id"]
        if row_id is None:
            return
        field = comment_target["field"]
        new_text = (comment_input.value or "").strip()
        update_cell(row_id, field, new_text, session_id=comment_target["session_id"])
        comment_dialog.close()
        ui.notify(f"Saved {field} (row #{row_id})", timeout=1.2)
        on_global_refresh()

    async def handle_unstar():
        """Remove selected rows from Pet Loads while keeping their log history."""
        selected = await grid.get_selected_rows()
        if not selected:
            ui.notify("Select at least one row checkbox first", type="warning")
            return
        ids = [row["id"] for row in selected]
        set_favorite(ids, False)
        ui.notify(f"Removed {len(ids)} row(s) from Pet Loads (kept in Reloading Log!)")
        on_global_refresh()

    def handle_add_row():
        """Insert a blank starter row tagged with the active cartridge filter."""
        add_blank_row(state["cartridge"], is_favorite=favorites_only)
        ui.notify(f"Added blank row to {state['cartridge']}")
        on_global_refresh()

    async def handle_delete_rows():
        """Permanently delete checked rows (cascades sessions & shots)."""
        selected = await grid.get_selected_rows()
        if not selected:
            ui.notify("Select at least one row checkbox first", type="warning")
            return
        ids = [row["id"] for row in selected]
        delete_rows(ids)
        ui.notify(f"Permanently deleted {len(ids)} row(s)")
        on_global_refresh()

    async def handle_export_markdown():
        """Download ONLY the selected rows as Joplin-ready Markdown."""
        selected = await grid.get_selected_rows()
        if not selected:
            ui.notify("Select at least one row checkbox first", type="warning")
            return
        scope = "Pet Loads" if favorites_only else "Reloading Log"
        title = f"{scope} — {len(selected)} Selected"
        filename = f"{scope.lower().replace(' ', '_')}_{len(selected)}_selected.md"
        ui.download(rows_to_markdown(selected, title), filename=filename)
        if actions_dialog is not None:
            actions_dialog.close()
        ui.notify(f"Exported {len(selected)} selected row(s) to {filename}")

    open_report = build_report_dialog() if show_report else None

    async def handle_view_report():
        """Open the Load Report popup displaying ALL checked/selected loads."""
        selected = await grid.get_selected_rows()
        open_report(selected)

    async def handle_selection_change():
        """Notify callers (e.g., Range Shot Logger) which row is checked."""
        if on_selection_change is None:
            return
        selected = await grid.get_selected_rows()
        on_selection_change(selected[0]["id"] if selected else None)

    if unstar_button is not None:
        unstar_button.on_click(handle_unstar)
    if report_button is not None:
        report_button.on_click(handle_view_report)
    add_row_button.on_click(handle_add_row)
    if delete_button is not None:
        delete_button.on_click(handle_delete_rows)
    if export_markdown_button is not None:
        export_markdown_button.on_click(handle_export_markdown)
    refresh_button.on_click(lambda: refresh())
    comment_save_button.on_click(handle_save_comment)
    grid.on("cellValueChanged", handle_cell_edit)
    grid.on("cellClicked", handle_cell_click)
    if on_selection_change is not None:
        grid.on("selectionChanged", handle_selection_change)

    refresh(rebuild_tabs=False)
    return refresh
