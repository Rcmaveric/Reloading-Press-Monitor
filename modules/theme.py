"""Reusable NiceGUI dark theme matching the Project Nocturne color palette."""

from nicegui import ui

# Project Nocturne Color Palette — stored as named constants so you can tweak
# a hex code in one place instead of hunting through every widget.
OBSIDIAN = "#171719"
CHARCOAL = "#242428"
DEEP_CRIMSON = "#650014"
BLACK_CHERRY = "#400B18"
DEEP_RUBY = "#8A1830"
AGED_SILVER = "#99969A"
IVORY = "#E5E0DF"


def apply_theme():
    """Apply dark mode, NiceGUI component colors, and page background styling."""
    # Call this inside @ui.page("/") so every browser tab gets the theme.
    ui.dark_mode().enable()

    # ui.colors() sets the Quasar/NiceGUI theme palette (buttons, switches, etc.).
    ui.colors(
        primary=DEEP_CRIMSON,
        secondary=BLACK_CHERRY,
        accent=DEEP_RUBY,
        dark=CHARCOAL,
        dark_page=OBSIDIAN,
    )

    # ui.query("body") targets the HTML <body> tag directly with CSS so the
    # page background and default text color match the palette everywhere.
    ui.query("body").style(
        f"background-color: {OBSIDIAN}; color: {IVORY};"
    )
