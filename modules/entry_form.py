"""Reusable New Entry form card with Cartridge filtering & ID/Group recipe prefill.

Workflow:
1. Pick an existing `Cartridge` (filters the `ID / Group` dropdown) or type a
   brand-new cartridge name.
2. Pick an existing `ID / Group` (Favorites ★ listed first) to automatically
   prefill every recipe spec (bullet, powder, brass, OAL, primer, notes) while
   preserving any live `rounds_loaded` count pushed from the Pico counter — OR
   type a brand-new `ID / Group` to create a fresh recipe.
3. Click Save Record to insert into SQLite and refresh all synced grids.
"""

from datetime import date
from nicegui import ui
from modules.db_config import BENCH_COLUMNS
from modules.db_store import fetch_cartridges, fetch_load_templates, insert_record

# Recipe fields auto-filled when picking an existing `ID / Group` template.
# Deliberately excludes `date_loaded` (defaults to today if blank) and
# `rounds_loaded` (preserves live counter value from the Press Monitor).
RECIPE_PREFILL_FIELDS = (
    "bullet_diameter",
    "bullet_weight",
    "bullet_mfg",
    "bullet_type",
    "powder_weight",
    "powder_type",
    "powder_volume",
    "brass_mfg",
    "case_length",
    "overall_length",
    "primer",
    "comments",
)


# =============================================================================
# ENTRY FORM BUILDER
# =============================================================================


def build_entry_form(state, on_saved, title="New Entry"):
    """Render the centered entry form and return (refresh_options, set_field)."""
    fields = {}
    template_map = {}
    suppress_events = {"on": False}

    def cartridge_options():
        """Fetch sorted unique cartridge names for the Cartridge dropdown."""
        return fetch_cartridges(favorites_only=False)

    def build_load_id_options(selected_cartridge=None):
        """Build {option_key: label} for `ID / Group` from Pet Loads (Favorites) only."""
        cart = (selected_cartridge or "").strip() or None
        templates = fetch_load_templates(cartridge=cart, favorites_only=True)
        template_map.clear()

        # Detect duplicate load_ids across cartridges when Cartridge is blank
        id_counts = {}
        for row in templates:
            lid = row["load_id"].strip()
            id_counts[lid] = id_counts.get(lid, 0) + 1

        options = {}
        for row in templates:
            lid = row["load_id"].strip()
            key = f"{lid} ({row['cartridge']})" if (not cart and id_counts[lid] > 1) else lid
            star = "★ " if row["is_favorite"] else ""
            wt = row.get("bullet_weight") or ""
            btype = row.get("bullet_type") or ""
            pwt = row.get("powder_weight") or ""
            ptype = row.get("powder_type") or ""
            bullet_part = f"{wt} {btype}".strip()
            powder_part = f"{pwt}gr {ptype}".strip() if pwt else ptype
            summary = " / ".join(part for part in (bullet_part, powder_part) if part)
            prefix = f"{row['cartridge']} | " if not cart else ""
            label = f"{star}{prefix}{lid} — {summary}" if summary else f"{star}{prefix}{lid}"
            options[key] = label
            template_map[key] = row
        return options

    def refresh_load_id_options(keep_value=True):
        """Sync `ID / Group` dropdown options with the current Cartridge filter."""
        current_val = load_id_select.value if keep_value else None
        options = build_load_id_options(cartridge_select.value)
        if current_val and current_val not in options:
            # Keep a newly typed custom load_id intact when refreshing options
            options[current_val] = current_val
        suppress_events["on"] = True
        try:
            load_id_select.set_options(options, value=current_val if keep_value else None)
            load_id_select.update()
        finally:
            suppress_events["on"] = False

    def clear_form():
        """Reset every input field, Cartridge filter, and ID/Group selector."""
        suppress_events["on"] = True
        try:
            cartridge_select.set_value(None)
            load_id_select.set_value(None)
            for widget in fields.values():
                widget.set_value("")
        finally:
            suppress_events["on"] = False
        refresh_load_id_options(keep_value=False)

    def refresh_cartridge_options():
        """Refresh Cartridge and ID/Group dropdowns after any DB change."""
        current_cart = cartridge_select.value
        opts = cartridge_options()
        if current_cart and current_cart not in opts:
            opts.append(current_cart)
        suppress_events["on"] = True
        try:
            cartridge_select.set_options(opts, value=current_cart)
            cartridge_select.update()
        finally:
            suppress_events["on"] = False
        refresh_load_id_options(keep_value=True)

    def set_field(column_name, value):
        """Programmatically fill a field (e.g., push live Pico count into rounds_loaded)."""
        text = "" if value is None else str(value)
        if column_name == "cartridge":
            cartridge_select.set_value(text or None)
        elif column_name == "load_id":
            load_id_select.set_value(text or None)
        elif column_name in fields:
            fields[column_name].set_value(text)

    def handle_cartridge_change(_event):
        """Filter the `ID / Group` dropdown whenever Cartridge changes."""
        if suppress_events["on"]:
            return
        refresh_load_id_options(keep_value=True)

    def handle_load_id_change(event):
        """Prefill recipe fields when an existing `ID / Group` is selected."""
        if suppress_events["on"]:
            return
        selected_key = event.value
        if not selected_key or selected_key not in template_map:
            return
        template = template_map[selected_key]

        suppress_events["on"] = True
        try:
            if not (cartridge_select.value or "").strip() and template.get("cartridge"):
                cartridge_select.set_value(template["cartridge"])
            for col in RECIPE_PREFILL_FIELDS:
                if col in fields:
                    fields[col].set_value(str(template.get(col, "") or ""))
            if "date_loaded" in fields and not str(fields["date_loaded"].value or "").strip():
                fields["date_loaded"].set_value(date.today().isoformat())
        finally:
            suppress_events["on"] = False

        ui.notify(f"Prefilled recipe from {template['load_id']} ({template['cartridge']})")

    def handle_save_record():
        """Validate cartridge, save to SQLite, and jump to that cartridge tab."""
        cartridge = (cartridge_select.value or "").strip()
        if not cartridge:
            ui.notify("Pick an existing cartridge or type a new one first!", type="warning")
            return

        selected_key = (load_id_select.value or "").strip()
        actual_load_id = (
            template_map[selected_key]["load_id"].strip()
            if selected_key in template_map
            else selected_key
        )
        record = {"cartridge": cartridge, "load_id": actual_load_id}
        for col, widget in fields.items():
            record[col] = "" if widget.value is None else str(widget.value).strip()

        insert_record(record)
        state["cartridge"] = cartridge  # Focus the saved (or newly created) sheet tab.
        clear_form()
        on_saved()
        ui.notify(f"Saved entry to '{cartridge}'")

    def handle_copy_record():
        """Copy the current form values as tab-separated text for spreadsheets."""
        selected_key = (load_id_select.value or "").strip()
        actual_load_id = (
            template_map[selected_key]["load_id"].strip()
            if selected_key in template_map
            else selected_key
        )
        parts = [str(cartridge_select.value or ""), actual_load_id]
        parts.extend(str(widget.value or "") for widget in fields.values())
        ui.clipboard.write("\t".join(parts))
        ui.notify("Copied tab-separated row to clipboard")

    with ui.card().classes("w-full mt-2"):
        ui.label(title).classes("text-lg font-medium w-full text-center")

        # Outer full-width scroll wrapper + inner mx-auto row: centers cleanly on
        # wide monitors and scrolls horizontally from the left on smaller tablets.
        with ui.row().classes("w-full overflow-x-auto pb-2"):
            with ui.row().classes("mx-auto items-end gap-3 flex-nowrap w-max"):
                cartridge_select = ui.select(
                    options=cartridge_options(),
                    label="Cartridge (filter / new)",
                    with_input=True,
                    new_value_mode="add-unique",
                    clearable=True,
                    on_change=handle_cartridge_change,
                ).classes("w-48 shrink-0")

                load_id_select = ui.select(
                    options=build_load_id_options(),
                    label="ID / Group (Pet Load / new)",
                    with_input=True,
                    new_value_mode="add-unique",
                    clearable=True,
                    on_change=handle_load_id_change,
                ).classes("w-56 shrink-0")

                for col, label, _width in BENCH_COLUMNS:
                    if col in ("cartridge", "load_id"):
                        continue
                    if "date" in col.lower():
                        fields[col] = (
                            ui.date_input(label=label, value="")
                            .classes("w-40 shrink-0")
                            .props("dense outlined")
                        )
                    elif col == "comments":
                        fields[col] = ui.input(label=label, value="").classes("w-52 shrink-0")
                    else:
                        fields[col] = ui.input(label=label, value="").classes("w-28 shrink-0")

        with ui.row().classes("w-full justify-center gap-2 mt-2"):
            ui.button("Clear", on_click=clear_form).props("flat color=grey-3")
            ui.button("Copy", on_click=handle_copy_record).props("outline color=grey-2")
            ui.button("Save Record", on_click=handle_save_record).props(
                "unelevated color=primary text-color=white"
            )

    return refresh_cartridge_options, set_field
