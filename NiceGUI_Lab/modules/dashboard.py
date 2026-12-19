from nicegui import ui
from modules.widgets import counter_card, logo_card, progress_card
from modules.status_panel import build_status_panel


def build_dashboard(counter_state, on_reset=None, on_increment=None):
    ui.label("Gipsy Industries: Computer").classes("text-2xl")
    ui.separator()

    with ui.row().classes("w-full justify-center items-stretch gap-4"):
        set_counter_display = counter_card(
            "Counter",
            f'{counter_state["count"]:04d}',
            width="w-72",
            on_reset=on_reset,
        )

        # Temporary button to simulate a microcontroller press
        ui.button("+1 Test Press", on_click=on_increment)

        with ui.column().classes("w-[900px] items-stretch gap-2"):
            logo_card("assets/logo2.png", width="w-full", size="w-80")

            setters = build_status_panel({
                "Indicator 1": lambda: ui.notify("Indicator 1 acknowledged"),
                "Indicator 2": lambda: ui.notify("Indicator 2 acknowledged"),
                "Indicator 3": lambda: ui.notify("Indicator 1 acknowledged"),
                "Indicator 4": lambda: ui.notify("Indicator 1 acknowledged"),
                "Indicator 5": lambda: ui.notify("Indicator 1 acknowledged")
            })

        progress_card("Powder Level", 0.5, width="w-72")

    return set_counter_display