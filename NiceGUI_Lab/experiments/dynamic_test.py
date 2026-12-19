from nicegui import ui


class Counter:

    def __init__(self):
        self.count = 0

        self.label = ui.label("0").classes("text-5xl")
        self.progress = ui.linear_progress(
            value=0,
            show_value=False
        ).classes("w-64")

        ui.button("Increment", on_click=self.increment)
        ui.button("Reset", on_click=self.reset)

    def increment(self):
        if self.count < 10:
            self.count += 1
        self.update()

    def reset(self):
        self.count = 0
        self.update()

    def update(self):
        self.label.set_text(str(self.count))
        self.progress.set_value(self.count / 10)


Counter()
Counter()

ui.run(port=8082, reload=False, show=False)