# To use this call by either build_inventory_form(
#    target_csv="projects.csv",
#    catalog_csv="templates.csv",
#    title="New Project Entry",
#)
#
# or
#
# reload_catalog = build_inventory_form(on_saved=lambda: reload_inventory())

import csv
from datetime import date
from nicegui import ui

def build_inventory_form(
    target_csv="data/Reloading_Log.csv",
    catalog_csv="data/Cartridge_Recipe.csv",
    key_column=None,
    title="Add Record",
    on_saved=None,
):
    # 1. Read target CSV headers
    with open(target_csv, newline="", encoding="utf-8") as file:
        fieldnames = csv.DictReader(file).fieldnames or []

    # 2. Load catalog CSV generically
    def load_catalog():
        with open(catalog_csv, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            headers = reader.fieldnames or []
            actual_key = key_column if key_column in headers else (headers[0] if headers else None)
            if actual_key is None:
                return {}, None
            return {
                row[actual_key]: row
                for row in reader
                if row.get(actual_key)
            }, actual_key

    catalog, active_key = load_catalog()
    fields = {}

    # Display only the key (e.g., Part ID)
    def make_options(data):
        return {key: key for key in data.keys()}

    # 3. Prefill any matching columns as strings
    def select_item(event):
        if event.value is None:
            clear_form(reset_selector=False)
            return

        row = catalog.get(event.value, {})
        for col, widget in fields.items():
            widget.set_value(str(row.get(col, "")))

    def clear_form(reset_selector=True):
        if reset_selector:
            selector.set_value(None)
        for widget in fields.values():
            widget.set_value("")

    def reload_catalog():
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
    
        with open(target_csv, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writerow(record)

        clear_form()

        if on_saved is not None:
            on_saved()

        ui.notify("Record saved")

    def copy_record():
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
                if "date" in col.lower():
                    with ui.input(label=col, value="").classes("w-36 shrink-0") as date_input:
                        with ui.menu().props("no-parent-event") as menu:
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
                            label="Part" or "Select",
                            clearable=True,
                            on_change=select_item,
                        ).classes("w-50 shrink-0")
            ui.button("Clear", on_click=clear_form)
            ui.button("Copy", on_click=copy_record)
            ui.button("Save Record", on_click=save_record)
            
            #ui.button("Reload Catalog", on_click=reload_catalog)

    def set_field(column_name, value):
        if column_name in fields:
            fields[column_name].set_value(str(value))

    return reload_catalog, set_field