# Run from the NiceGUI_Lab directory:
#   python3 -m tests.slider_test

from nicegui import ui
from modules.slider_card import build_slider_card
from modules.theme import apply_theme


@ui.page("/")
def main_page():
    apply_theme()

    ui.label("Slider widget test — simulation only").classes("text-xl")
    with ui.row().classes("w-full justify-center items-start gap-4"):
        build_slider_card("Channel 1")
        build_slider_card("Channel 2", value=25)


if __name__ == "__main__":
    ui.run(
        title="Slider Widget Test",
        host="127.0.0.1",
        port=8086,
        reload=False,
        show=False,
    )
