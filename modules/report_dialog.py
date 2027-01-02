"""Reusable on-demand Load Report popup dialog (Data Analysis & Range Buddy).

Displays ALL checked/selected loads stacked cleanly in one scrollable report
mimicking example_complete_report.md, loading ONLY the target photos for those
selected rows (minimal RAM and cellular bandwidth).
"""

from nicegui import ui
from modules.db_config import PHOTOS_DIR
from modules.db_store import fetch_shots_for_log
from modules.markdown_export import build_joplin_report_md

# Report heading colors (`report_cyan`, `report_gold`, `report_orchid`,
# `report_lime`) are registered centrally in `modules/theme.py` so importing
# this module never overwrites the main `app.colors(...)` palette.

# =============================================================================
# REPORT DIALOG BUILDER
# =============================================================================


def build_report_dialog(photos_dir=PHOTOS_DIR):
    """Build the multi-load Report dialog and return open_report(selected_rows)."""
    current = {"items": []}

    def render_section_table(heading, pairs):
        """Render a gold-headed single-row key/value summary table."""
        ui.label(heading).classes("text-lg font-semibold mt-1 text-report-gold")
        columns = [
            {"name": f"c{idx}", "label": header, "field": f"c{idx}", "align": "left"}
            for idx, (header, _value) in enumerate(pairs)
        ]
        row_data = {
            f"c{idx}": (str(value) if value not in (None, "") else "—")
            for idx, (_header, value) in enumerate(pairs)
        }
        row_data["id"] = heading
        ui.table(
            columns=columns,
            rows=[row_data],
            row_key="id",
            pagination=0,
            pagination_controls=False,
        ).classes("w-full").props("dense flat bordered")

    def render_one_load(row, shots):
        """Render one complete Shot_Test_Template.md section for a single batch."""
        title = f"Test Group {row.get('load_id') or row['id']}"
        if row.get("cartridge"):
            title += f" — {row['cartridge']}"
        ui.label(title).classes("text-2xl font-bold text-report-cyan")

        render_section_table(
            "Load Details",
            [
                ("ID", row.get("load_id")),
                ("Bullet Dia", row.get("bullet_diameter")),
                ("Bullet Wt", row.get("bullet_weight")),
                ("Mold / Mfg", row.get("bullet_mfg")),
                ("Style", row.get("bullet_type")),
                ("Pwd Gr", row.get("powder_weight")),
                ("Powder", row.get("powder_type")),
                ("Brass", row.get("brass_mfg")),
                ("COL", row.get("overall_length")),
                ("Primer", row.get("primer")),
            ],
        )
        render_section_table(
            "Test Information",
            [
                ("Date", row.get("date_fired")),
                ("Weapon", row.get("weapon")),
                ("BC", row.get("ballistic_coeff")),
                ("Temp", row.get("temp")),
                ("BP", row.get("bp")),
                ("Altitude", row.get("altitude")),
            ],
        )
        render_section_table(
            "Velocity Statistics (computed live from shots)",
            [
                ("Shots", row.get("chrono_rounds")),
                ("AVG", row.get("average_velocity")),
                ("StdDev", row.get("standard_deviation")),
                ("Min", row.get("low_velocity")),
                ("Max", row.get("high_velocity")),
                ("Spread", row.get("extreme_spread")),
                ("TrueMV", row.get("true_mv")),
                ("FT-LBS", row.get("muzzle_energy")),
                ("PF", row.get("power_factor")),
                ("Group (in)", row.get("group_size")),
            ],
        )

        ui.label("Individual Shots and Target").classes("text-lg font-semibold mt-2 text-report-orchid")
        with ui.grid(columns=2).classes("w-full gap-4"):
            with ui.column().classes("w-full"):
                ui.label("Individual shot data").classes("font-medium text-sm")
                if shots:
                    shot_columns = [
                        {"name": "shot_num", "label": "#", "field": "shot_num", "align": "right"},
                        {"name": "fps", "label": "FPS", "field": "fps", "align": "right"},
                        {"name": "ft_lbs", "label": "FT-LBS", "field": "ft_lbs", "align": "right"},
                        {"name": "power_factor", "label": "PF", "field": "power_factor", "align": "right"},
                    ]
                    shot_rows = [
                        {
                            "id": shot["id"],
                            "shot_num": shot["shot_num"],
                            "fps": f"{shot['fps']:g}",
                            "ft_lbs": f"{shot['ft_lbs']:g}",
                            "power_factor": f"{shot['power_factor']:g}",
                        }
                        for shot in shots
                    ]
                    ui.table(
                        columns=shot_columns,
                        rows=shot_rows,
                        row_key="id",
                        pagination=0,
                        pagination_controls=False,
                    ).classes("w-full").props("dense flat bordered")
                else:
                    ui.label("No individual shot readings linked to this batch yet.").classes(
                        "text-xs text-grey-5 italic"
                    )

            with ui.column().classes("w-full items-center"):
                ui.label("Target photo").classes("font-medium text-sm self-start")
                photo_name = (row.get("group_photo") or "").strip()
                if photo_name and (photos_dir / photo_name).is_file():
                    ui.image(f"/group_photos/{photo_name}").classes("w-full max-h-72 rounded").props("fit=contain")
                else:
                    ui.label("No target photo attached.").classes("text-xs text-grey-5 italic py-8")

        ui.label("Notes and Observations").classes("text-lg font-semibold mt-2 text-report-lime")
        ui.label(f"Reloading Comments: {row.get('comments') or '—'}").classes("text-sm")
        ui.label(f"Range Comments: {row.get('range_comments') or '—'}").classes("text-sm")

    @ui.refreshable
    def render_report_body():
        """Render ALL currently selected loads stacked cleanly."""
        for idx, (row, shots) in enumerate(current["items"]):
            if idx > 0:
                ui.separator().classes("my-2")
            render_one_load(row, shots)

    with ui.dialog() as dialog:
        with ui.card().classes("w-[940px] max-w-[95vw] max-h-[90vh] overflow-y-auto gap-3"):
            with ui.column().classes("w-full gap-4"):
                render_report_body()
            ui.separator()
            with ui.row().classes("w-full items-center justify-between gap-2"):
                count_label = ui.label("").classes("text-xs text-grey-5")
                with ui.row().classes("gap-2"):
                    export_report_button = ui.button(
                        "Export Report (.md)", icon="description"
                    ).props("dense outline color=grey-2")
                    ui.button("Close", on_click=dialog.close).props("dense flat")

    def open_report(selected_rows):
        """Render ONLY the selected rows stacked inside the scrollable report popup."""
        if not selected_rows:
            ui.notify("Select at least one row checkbox first", type="warning")
            return
        # Keep display order matching the grid (sorted cleanly by row ID ascending)
        ordered = sorted(selected_rows, key=lambda row: row["id"])
        items = [
            (row, fetch_shots_for_log(row["id"], session_id=row.get("session_id")))
            for row in ordered
        ]
        current["items"] = items

        count_label.set_text(f"Showing {len(items)} selected load(s)")
        render_report_body.refresh()
        dialog.open()

    def handle_export_current():
        """Download all displayed selected loads into one combined Joplin Markdown file."""
        items = current["items"]
        if not items:
            return
        if len(items) == 1:
            row = items[0][0]
            filename = f"report_{row.get('load_id') or row['id']}.md".replace(" ", "_")
        else:
            filename = f"report_{len(items)}_selected_loads.md"
        ui.download(build_joplin_report_md(items), filename=filename)
        ui.notify(f"Exported {len(items)} load(s) to {filename}")

    export_report_button.on_click(handle_export_current)
    return open_report
