"""Reusable AG Grid spreadsheet editor backed by a local CSV file."""

import csv
import os
from pathlib import Path
from nicegui import ui


def build_csv_editor(filename, title, on_saved=None):
    """Build an editable spreadsheet tab for `filename` and return `reload_grid`."""
    csv_path = Path(filename)
    # Write to a temp file first, then swap it into place with os.replace()
    # (atomic save) so a crash mid-write cannot leave a corrupted/half-written CSV.
    temp_path = csv_path.with_suffix(".csv.tmp")

    ui.label(title).classes("text-2xl")
    ui.separator()

    # Read CSV
    with open(csv_path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

        if not fieldnames:
            raise ValueError("CSV has no column headers")

        rows = list(reader)

    # Generate AG Grid column definitions straight from the CSV headers.
    columns = [
        {"field": name}
        for name in fieldnames
    ]

    # Create spreadsheet (AG Grid runs in the browser, not on the Pi)
    grid = ui.aggrid({
        "columnDefs": columns,
        "rowData": rows,
        "defaultColDef": {
            "editable": True,
            "sortable": True,
            "filter": True,
            "resizable": True,
        },
        # Commits the active cell edit when the user clicks Save without pressing Enter.
        "stopEditingWhenCellsLoseFocus": True,
        "rowSelection": {
            "mode": "multiRow",
        },
    }).classes("w-full").style("height: calc(100dvh - 300px)")

    # Add empty row
    def add_row():
        new_row = {
            name: ""
            for name in fieldnames
        }

        grid.run_grid_method(
            "applyTransaction",
            {"add": [new_row]},
        )

    # Reload CSV from disk into the browser grid
    def reload_grid():
        with open(csv_path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames != fieldnames:
                ui.notify("CSV headers changed. Restart editor.")
                return

            rows = list(reader)

        grid.options["rowData"] = rows
        grid.update()

        ui.notify("Spreadsheet reloaded")

    # Delete selected rows
    # WHY `async` / `await`? Because AG Grid lives inside the user's browser.
    # Python has to send a message asking the browser for the selected rows and
    # `await` (pause without freezing the server) until the browser replies.
    async def delete_rows():
        selected = await grid.get_selected_rows()

        if not selected:
            ui.notify("No rows selected")
            return

        rows = await grid.get_client_data()

        # Remove one matching entry per selected row (guarded so a mismatched
        # row dict won't crash with ValueError). Note: if you have identical
        # blank rows, this removes the first matching copy for each selection.
        remaining = list(rows)
        for row in selected:
            if row in remaining:
                remaining.remove(row)

        grid.options["rowData"] = remaining
        grid.update()

        ui.notify("Selected rows removed")

    # Read spreadsheet (debug helper; button commented out below)
    async def read_grid():
        edited_rows = await grid.get_client_data()

        for row in edited_rows:
            print(row)

        ui.notify("Spreadsheet data retrieved")

    # Save CSV
    async def save_grid():
        edited_rows = await grid.get_client_data()

        # Guard against unexpected extra keys before overwriting the CSV.
        for number, row in enumerate(edited_rows, start=1):
            extra_fields = set(row) - set(fieldnames)

            if extra_fields:
                print("Invalid row:", number)
                print("Unexpected fields:", extra_fields)
                ui.notify("Save cancelled: unexpected fields")
                return

        # Step 1: write the full updated CSV to temp_path.
        with open(temp_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
            )

            writer.writeheader()
            writer.writerows(edited_rows)

        # Step 2: atomically swap the temp file over the real CSV file.
        os.replace(temp_path, csv_path)

        if on_saved is not None:
            on_saved()

        ui.notify("Spreadsheet saved successfully")

        # Debug logs (safe to remove once you don't need them)
        print("CSV saved:", csv_path)
        print("Save callback:", on_saved)

    # Toolbar
    with ui.row().classes("w-full items-center gap-2"):
        ui.button("Save", on_click=save_grid)
        ui.button("Add Row", on_click=add_row)
        ui.button("Delete Row", on_click=delete_rows)
        ui.button("Reload CSV", on_click=reload_grid)
        # ui.button("Read Grid", on_click=read_grid)

    return reload_grid
