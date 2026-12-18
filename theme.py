from nicegui import ui

# Project Nocturne Color Palette
OBSIDIAN = "#171719"
CHARCOAL = "#242428"
DEEP_CRIMSON = "#650014"
BLACK_CHERRY = "#400B18"
DEEP_RUBY = "#8A1830"
AGED_SILVER = "#99969A"
IVORY = "#E5E0DF"

def apply_theme():
    ui.dark_mode().enable()

    ui.colors(
        primary=DEEP_CRIMSON,
        secondary=BLACK_CHERRY,
        accent=DEEP_RUBY,
        dark=CHARCOAL,
        dark_page=OBSIDIAN
    )

    ui.query("body").style(
        f"background-color: {OBSIDIAN}; color: {IVORY};"
    )