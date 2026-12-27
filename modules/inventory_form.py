# To use this, call either:
#   build_inventory_form(
#       target_csv="projects.csv",
#       catalog_csv="templates.csv",
#       title="New Project Entry",
#   )
# or:
#   reload_catalog, set_field = build_inventory_form(
#       on_saved=lambda: reload_inventory()
#   )

import csv
from nicegui import ui


def build_inventory_form(
    target_csv="data/Reloading_Log.csv",
    catalog_csv="data/Cartridge_Recipe.csv",
    key_column=None,
    title="Add Record",
    on_saved=None,
):
    # 1. Read target CSV headers — the form automatically creates one input box
    #    per column header, so reusing this module on a different CSV just works.
    with open(target_csv, newline="", encoding="utf-8") as file:
        fieldnames = csv.DictReader(file).fieldnames or []

    # 2. Load catalog CSV generically (lookup table for prefilling the form)
    def load_catalog():
        with open(catalog_csv, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            headers = reader.fieldnames or []
            # Fall back to the first column when key_column isn't specified or missing.
            actual_key = key_column if key_column in headers else (headers[0] if headers else None)
            if actual_key is None:
                return {}, None
            # Dict comprehension: maps {key_value: full_row_dict}, skipping blank keys.
            return {
                row[actual_key]: row
                for row in reader
                if row.get(actual_key)
            }, actual_key

    catalog, active_key = load_catalog()
    # Maps each CSV column name -> its NiceGUI input widget.
    fields = {}

    # Display only the key (e.g., Part ID / Recipe Name) in the dropdown.
    def make_options(data):
        return {key: key for key in data.keys()}

    # Normalize CSV column names so casing/underscore differences (e.g. "bullet_type"
    # vs "Bullet Type") still prefill cleanly if headers are edited in Excel later.
    def normalize_key(name):
        return name.strip().lower().replace("_", " ")

    # 3. Prefill any matching columns as strings when a catalog item is picked.
    #    NiceGUI passes an event object; event.value is the selected key (or None).
    def select_item(event):
        if event.value is None:
            clear_form(reset_selector=False)
            return

        row = catalog.get(event.value, {})
        normalized_row = {normalize_key(k): v for k, v in row.items()}
        for col, widget in fields.items():
            # Convert to str because CSV values/widgets expect text values here.
            widget.set_value(str(normalized_row.get(normalize_key(col), "")))

    def clear_form(reset_selector=True):
        if reset_selector:
            selector.set_value(None)
        for widget in fields.values():
            widget.set_value("")

    def reload_catalog():
        # `nonlocal` lets this inner function replace `catalog` and `active_key`
        # inside build_inventory_form() instead of creating new local variables.
        nonlocal catalog, active_key
        catalog, active_key = load_catalog()
        selector.set_options(make_options(catalog), value=None)
        selector.update()

    def save_record():
        if not fieldnames:
            ui.notify("No columns found in target CSV")
            return

        record = {
            col: "" if widget.value is None else str(widget.value)
            for col, widget in fields.items()
        }

        # Mode "a" appends a single row; newline="" prevents blank lines in CSVs.
        with open(target_csv, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writerow(record)

        clear_form()

        if on_saved is not None:
            on_saved()

        ui.notify("Record saved")

    def copy_record():
        # Tab-separated text pastes straight into Excel / Google Sheets columns.
        text = "\t".join(
            str(widget.value) if widget.value is not None else ""
            for widget in fields.values()
        )

        ui.clipboard.write(text)

    # 4. Build the UI
    with ui.card().classes("w-full"):
        ui.label(title).classes("text-xl")

        # Single horizontal row (scrolls horizontally if narrower than the screen)
        with ui.row().classes("w-full justify-center items-end gap-3 flex-nowrap overflow-x-auto pb-2"):
            for col in fieldnames:
                # Any column with "date" in its header automatically gets a calendar popup.
                if "date" in col.lower():
                    with ui.input(label=col, value="").classes("w-36 shrink-0") as date_input:
                        # `no-parent-event` keeps the menu from auto-toggling weirdly;
                        # we open/close it explicitly via menu.open / menu.close below.
                        with ui.menu().props("no-parent-event") as menu:
                            # Two-way binding between the calendar picker and the text box.
                            with ui.date().bind_value(date_input):
                                with ui.row().classes("justify-end"):
                                    ui.button("Close", on_click=menu.close).props("flat")
                        with date_input.add_slot("append"):
                            ui.icon("edit_calendar").on("click", menu.open).classes("cursor-pointer")
                        date_input.on("click", menu.open)
                    fields[col] = date_input
                else:
                    fields[col] = ui.input(label=col, value="").classes("w-32 shrink-0")

        with ui.row().classes("w-full justify-center gap-2 mt-2"):
            selector = ui.select(
                options=make_options(catalog),
                label="Loads",
                clearable=True,
                on_change=select_item,
            ).classes("w-50 shrink-0")
            ui.button("Clear", on_click=clear_form)
            ui.button("Copy", on_click=copy_record)
            ui.button("Save Record", on_click=save_record)

            # ui.button("Reload Catalog", on_click=reload_catalog)

    # Helper returned to callers (e.g. main.py pushes the live press count into "Quantity").
    def set_field(column_name, value):
        if column_name in fields:
            fields[column_name].set_value(str(value))

    # Returns two callbacks as a tuple: main.py unpacks them with
    # `reload_catalog, set_form_field = build_inventory_form(...)`.
    return reload_catalog, set_field
