from nicegui import ui
from modules.widgets import picture_card
from modules.slider_card import build_slider_card


def build_image_panel():

    with ui.row().classes("w-full justify-center items-stretch gap-8"):
        build_slider_card("Channel 1")
        picture_card("Potato Cam", "assets/sample1.jpg")
        picture_card("Endoscope Cam", "assets/sample2.png")
        build_slider_card("Channel 2", value=25)