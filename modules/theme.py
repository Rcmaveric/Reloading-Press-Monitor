"""Shared NiceGUI dark theme matching the Project Nocturne color palette.

Registers both the Project Nocturne palette and the Load Report heading colors
in ONE `app.colors(...)` call so importing `report_dialog.py` never overwrites
the main theme colors in NiceGUI 4.2+. Also injects lightweight CSS overrides
so AG Grid selections/checkboxes and focused dark-mode inputs stay readable
and cohesive with Project Nocturne.
"""

from nicegui import app, ui

# =============================================================================
# PROJECT NOCTURNE COLOR PALETTE
# =============================================================================

OBSIDIAN = "#171719"      # Page background
CHARCOAL = "#242428"      # Card background
DEEP_CRIMSON = "#650014"  # Primary filled buttons & active selection pills
BLACK_CHERRY = "#400B18"  # Secondary controls
DEEP_RUBY = "#8A1830"     # Accent highlights
BRIGHT_RUBY = "#D94A64"   # High-contrast indicator / focus / accent on dark cards
AGED_SILVER = "#99969A"   # Muted helper text
IVORY = "#E5E0DF"         # Primary text

# Named semantic colors for Load Report headings
REPORT_CYAN = "#00FFFF"
REPORT_GOLD = "#FFD700"
REPORT_ORCHID = "#BA55D3"
REPORT_LIME = "#32CD32"

# Register ALL app-wide Quasar/NiceGUI colors once at import (NiceGUI 4.2+).
app.colors(
    primary=DEEP_CRIMSON,
    secondary=BLACK_CHERRY,
    accent=DEEP_RUBY,
    dark=CHARCOAL,
    dark_page=OBSIDIAN,
    info=BRIGHT_RUBY,
    report_cyan=REPORT_CYAN,
    report_gold=REPORT_GOLD,
    report_orchid=REPORT_ORCHID,
    report_lime=REPORT_LIME,
)

# CSS overrides so AG Grid row highlights/checkboxes and focused Quasar dark
# inputs match Project Nocturne instead of falling back to blue or dark-on-dark.
NOCTURNE_CSS = f"""
<style>
  .ag-theme-quartz-dark, .ag-theme-balham-dark, .ag-theme-alpine-dark {{
    --ag-accent-color: {BRIGHT_RUBY};
    --ag-selected-row-background-color: rgba(138, 24, 48, 0.36);
    --ag-row-hover-color: rgba(217, 74, 100, 0.14);
    --ag-range-selection-border-color: {BRIGHT_RUBY};
    --ag-checkbox-checked-color: {BRIGHT_RUBY};
    --ag-input-focus-border-color: {BRIGHT_RUBY};
  }}
  .q-field--dark.q-field--focused .q-field__label {{
    color: {IVORY} !important;
  }}
  .q-field--dark.q-field--focused .q-field__control:before,
  .q-field--dark.q-field--focused .q-field__control:after {{
    border-color: {BRIGHT_RUBY} !important;
    color: {BRIGHT_RUBY} !important;
  }}
  .q-checkbox--dark .q-checkbox__inner--truthy,
  .q-checkbox--dark .q-checkbox__inner--indet {{
    color: {BRIGHT_RUBY} !important;
  }}
</style>
"""


# =============================================================================
# PAGE THEME HELPER
# =============================================================================


def apply_theme():
    """Apply dark mode, Nocturne CSS overrides, and page colors per tab."""
    ui.dark_mode().enable()
    ui.add_head_html(NOCTURNE_CSS)
    ui.query("body").style(f"background-color: {OBSIDIAN}; color: {IVORY};")
