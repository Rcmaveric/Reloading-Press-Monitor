"""Database Buddy — Pure SQLite reloading & range data manager (port 8082).

Zero Raspberry Pi / serial / camera dependencies — runs anywhere (Pi, laptop,
or desktop). Manages the shared WAL-mode `data/reloading.db` alongside:
- Press Monitor (`main.py`, :8081 — bench press monitor + Picos + cameras)
- Range Buddy (`range_buddy.py`, :8083 — field shot capture + target cam + chrono)

Nested tabs inside Reloading Log:
- Bench Log   -> Bench columns + Bench New Entry form (add batches & new calibers)
- Range Notes -> Range columns + Range Info & Shot Logger panel (+ Photo picker)
- View All    -> Full-column AgGrid + compact linked Shots panel underneath

Top tab: Pet Loads (Favorites) synced live via the clickable Fav checkbox.
"""

from nicegui import app, ui
from modules.db_config import BENCH_COLUMNS, DB_PATH, FULL_COLUMNS, PHOTOS_DIR, RANGE_COLUMNS
from modules.db_store import ensure_database
from modules.entry_form import build_entry_form
from modules.log_grid import build_grid_view
from modules.range_entry_panel import build_range_entry_panel
from modules.shots_panel import build_shots_panel
from modules.theme import apply_theme

# =============================================================================
# STATIC ASSETS
# =============================================================================

PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
app.add_static_files("/group_photos", str(PHOTOS_DIR))


# =============================================================================
# PAGE ENTRY POINT
# =============================================================================

@ui.page("/")
def index():
    """Render Database Buddy (Bench, Range, View All AgGrid, and Pet Loads)."""
    apply_theme()
    ui.page_title("Database Buddy")

    ensure_database(DB_PATH)

    state = {"cartridge": "All"}
    all_refreshers = []

    def refresh_all():
        """Refresh every synced grid view, dropdown, and shots panel after any write."""
        for refresher in all_refreshers:
            refresher()

    with ui.row().classes("w-full items-center justify-between px-2"):
        ui.label("Database Buddy").classes("text-xl font-medium")
        ui.label("Pure SQLite manager — Bench Entry -> Range Shots -> Reports & Joplin Export.").classes(
            "text-xs text-grey-5"
        )

    with ui.tabs().classes("w-full").props("active-color=white indicator-color=info") as top_tabs:
        log_tab = ui.tab("Reloading Log")
        favorites_tab = ui.tab("Pet Loads (Favorites)")

    with ui.tab_panels(top_tabs, value=log_tab).classes("w-full"):
        with ui.tab_panel(log_tab).classes("p-1"):
            with ui.tabs().classes("w-full").props(
                "dense align=left active-color=white indicator-color=info"
            ) as sub_tabs:
                bench_tab = ui.tab("Bench Log")
                range_tab = ui.tab("Range Notes")
                view_all_tab = ui.tab("View All")

            with ui.tab_panels(sub_tabs, value=bench_tab).classes("w-full"):
                # 1. Bench Log + Bench New Entry form
                with ui.tab_panel(bench_tab).classes("p-2"):
                    all_refreshers.append(
                        build_grid_view(BENCH_COLUMNS, False, state, refresh_all)
                    )
                    refresh_cartridges, _set_form_field = build_entry_form(
                        state, refresh_all, title="New Bench Entry"
                    )
                    all_refreshers.append(refresh_cartridges)

                # 2. Range Notes + Range Info & Shot Logger (+ Photo picker)
                with ui.tab_panel(range_tab).classes("p-2"):
                    select_load_box = {"fn": None}

                    def on_range_selection(row_id):
                        if select_fn := select_load_box["fn"]:
                            select_fn(row_id)

                    all_refreshers.append(
                        build_grid_view(
                            RANGE_COLUMNS,
                            False,
                            state,
                            refresh_all,
                            on_selection_change=on_range_selection,
                        )
                    )
                    refresh_range_panel, select_load = build_range_entry_panel(state, refresh_all)
                    select_load_box["fn"] = select_load
                    all_refreshers.append(refresh_range_panel)

                # 3. View All (AgGrid matching Bench/Range + linked Shots panel below)
                with ui.tab_panel(view_all_tab).classes("p-2"):
                    select_shot_load_box = {"fn": None}

                    def on_view_all_selection(row_id):
                        if select_shot_load_box["fn"] is not None:
                            select_shot_load_box["fn"](row_id)

                    all_refreshers.append(
                        build_grid_view(
                            FULL_COLUMNS,
                            False,
                            state,
                            refresh_all,
                            show_column_picker=True,
                            on_selection_change=on_view_all_selection,
                        )
                    )
                    refresh_shots_panel, select_shot_load = build_shots_panel(state, refresh_all)
                    select_shot_load_box["fn"] = select_shot_load
                    all_refreshers.append(refresh_shots_panel)

        with ui.tab_panel(favorites_tab).classes("p-2"):
            ui.label(
                "Synced from Reloading Log via the Fav checkbox. "
                "Unchecking Fav or clicking 'Unstar Selected' keeps the original log row."
            ).classes("text-xs text-grey-5 mb-2")
            all_refreshers.append(
                build_grid_view(BENCH_COLUMNS, True, state, refresh_all)
            )


if __name__ == "__main__":
    # Wrap ui.run() so Ctrl+C exits cleanly instead of dumping a traceback.
    try:
        ui.run(
            title="Database Buddy",
            host="0.0.0.0",
            port=8082,
            reload=False,
            show=False,
        )
    except KeyboardInterrupt:
        print("\nDatabase Buddy stopped (Ctrl+C).")
