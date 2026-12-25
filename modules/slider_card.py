from nicegui import ui

def build_slider_card(
    name,
    value=0,
    auto=False,
    on_speed_change=None,
    on_auto_change=None,
    on_feed_change=None,
):
    # Create the card
    with ui.card().classes("w-40 items-center justify-center gap-3"):
        # Functions and methods:
        def handle_speed(e):
            if on_speed_change is not None:
                on_speed_change(int(e.value))

        def handle_auto(e):
            if on_auto_change is not None:
                on_auto_change(bool(e.value))

        def handle_feed(active):
            if on_feed_change is not None:
                on_feed_change(active)
        
        def set_speed(new_value):
            slider.set_value(new_value)

        def set_auto(new_state):
            auto_switch.set_value(bool(new_state))

        # Card label
        ui.label(name).classes("text-base font-medium text-center")
        
        # The Slider
        slider = ui.slider(min=0, max=100, step=5, value=value, on_change=handle_speed).props(
            "vertical reverse label markers",
        ).classes("h-48")
        
        # The motor value
        ui.label().classes("text-2xl font-medium").bind_text_from(
            slider, "value", backward=lambda v: f"{v:.0f}%"
        )
        # The buttons
        auto_switch = ui.switch("Auto", value=auto, on_change=handle_auto)
        feed_btn = ui.button("Feed").classes("w-full select-none")
        # Momentary hold button: mouse + touch events, with leave/cancel as safety stops
        feed_btn.on("mousedown", lambda: handle_feed(True))
        feed_btn.on("mouseup", lambda: handle_feed(False))
        feed_btn.on("mouseleave", lambda: handle_feed(False))
        feed_btn.on("touchstart", lambda: handle_feed(True))
        feed_btn.on("touchend", lambda: handle_feed(False))
        feed_btn.on("touchcancel", lambda: handle_feed(False))

    # Return setter functions ("remote controls") so main.py can sync
    # this card when a physical button changes on the Pico.
    return set_speed, set_auto