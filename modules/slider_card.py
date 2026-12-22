"""Reusable UI-only percentage slider card. No hardware or external I/O."""

from nicegui import ui


def build_slider_card(name, value=0, enabled=False):
    """Create an independent named slider with a local on/off switch."""
    with ui.card().classes("w-36 items-center justify-center gap-3"):
        ui.label(name).classes("text-base font-medium text-center")

        slider = ui.slider(min=0, max=100, step=1, value=value).props(
            "vertical reverse label"
        ).classes("h-48")

        # NiceGUI DATA BINDING: automatically keeps this label in sync with the
        # slider — no manual timer or on_change callback needed!
        # `backward=` formats the raw number (e.g. 25 -> "25%").
        ui.label().classes("text-2xl font-medium").bind_text_from(
            slider, "value", backward=lambda v: f"{v:.0f}%"
        )

        # The switch only changes whether the local slider is editable.
        # Turning it off keeps the selected percentage.
        toggle = ui.switch("Enabled", value=enabled)
        # Same auto-sync trick: disables/enables the slider whenever the switch flips.
        slider.bind_enabled_from(toggle, "value")
