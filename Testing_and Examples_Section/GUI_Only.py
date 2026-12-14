#!/usr/bin/env python3
"""2020 Tkinter interface — nostalgia / visual-only edition.

Original author: Rcmaveric, 07 Nov 2020.
Original acknowledgements: Brian Oakley (Stack Overflow), DarkElfinAngel
(Raspberry Pi forum), and the open-source community.
Original logo belongs to castbullets.gunloads; all rights remain theirs.

Adapted from the supplied legacy code for viewing its appearance only.
No GPIO, sensors, motors, relays, camera capture, CSV access, or live data.
All displayed readings are fixed historical placeholders, not measurements.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent


# Original menu arrangement. Data actions are visual placeholders only.
class MenuBar(tk.Menu):
    def __init__(self, master, add_remove):
        super().__init__(master)
        fileMenu = tk.Menu(self, tearoff=False)
        loadsMenu = tk.Menu(self, tearoff=False)
        helpMenu = tk.Menu(self, tearoff=False)
        self.add_cascade(label="File", underline=0, menu=fileMenu)
        fileMenu.add_command(label="Copy", underline=0)
        fileMenu.add_command(label="Exit", underline=1, command=master.destroy)
        self.add_cascade(label="Loads", underline=0, menu=loadsMenu)
        loadsMenu.add_command(label="Add/Remove", underline=0, command=add_remove)
        self.add_cascade(label="Help", underline=0, menu=helpMenu)
        helpMenu.add_command(label="User Manual", underline=0)
        helpMenu.add_command(label="About", underline=0, command=lambda:
            messagebox.showinfo("Welcome", "I am RCMaveric and this is the Ammo Computer.\n"
                "My name is Ryan Conner and this is my adventure.\n"
                "Original interface: 07 November 2020.\n"
                "Nostalgia edition — visual only; no equipment connected.", parent=master))


# Empty visual replica of the original editor; no CSV or saved records.
class Recipe_Editor(tk.Frame):
    def __init__(self, master, window, window_title):
        super().__init__(master)
        window.title(window_title)
        self.data_display = tk.Frame(window)
        self.data_display.pack(side="top")
        self.TableMargin = tk.Frame(self.data_display)
        self.TableMargin.pack(side="right")
        labels = ("Cartridge", "Caliber", "Bullet", "Bullet Type", "Charge",
                  "Powder Type", "Charge Vol.", "Case", "Case Len.", "COAL", "Primer")
        columns = tuple(str(i) for i in range(len(labels)))
        self.scrollbarx = ttk.Scrollbar(self.TableMargin, orient="horizontal")
        self.scrollbary = ttk.Scrollbar(self.TableMargin, orient="vertical")
        self.tree = ttk.Treeview(self.TableMargin, columns=columns, selectmode="extended",
                                 yscrollcommand=self.scrollbary.set,
                                 xscrollcommand=self.scrollbarx.set)
        self.scrollbary.config(command=self.tree.yview)
        self.scrollbary.pack(side="right", fill="y")
        self.scrollbarx.config(command=self.tree.xview)
        self.scrollbarx.pack(side="bottom", fill="x")
        self.tree.column("#0", stretch=False, minwidth=0, width=0)
        for column, label in zip(columns, labels):
            self.tree.heading(column, text=label, anchor="w")
            self.tree.column(column, stretch=False, minwidth=0, width=75)
        self.tree.pack()
        self.data_input_frame = ttk.LabelFrame(window, text="Add New Recipe")
        for i, label in enumerate(labels):
            tk.Label(self.data_input_frame, text=label).grid(column=i, row=0)
            ttk.Entry(self.data_input_frame, width=20 if i == 0 else 10,
                      state="readonly").grid(column=i, row=1)
        ttk.Button(self.data_input_frame, text="Save", width=10).grid(column=0, row=3)
        self.data_input_frame.pack(side="bottom")
        self.button_frame = tk.Frame(self.data_display)
        self.button_frame.pack(side="right")
        ttk.Button(self.button_frame, text="Delete", width=10).pack()


class FormBox(ttk.LabelFrame):
    def __init__(self, master):
        super().__init__(master, text="Reloading Log")
        self.formz_frame = tk.Frame(self)
        labels = ("Date", "Caliber", "Bul MFG", "Bul Type", "Pwd CH", "Pwd",
                  "Pwd Vol", "Case", "Length", "COAL", "Primer")
        widths = (10, 20, 10, 10, 6, 10, 6, 10, 5, 10, 7)
        for i, (label, width) in enumerate(zip(labels, widths)):
            ttk.Label(self.formz_frame, text=label).grid(column=i, row=0)
            entry = ttk.Entry(self.formz_frame, width=width)
            entry.grid(column=i, row=1)
            if i == 0:
                entry.insert(0, datetime.now().strftime("%d%b%Y"))
            entry.configure(state="readonly")
        self.formz_frame.grid(column=0, row=0)
        self.button_frame = tk.Frame(self)
        ttk.Button(self.button_frame, text="Clear").grid(column=0, row=0)
        ttk.Button(self.button_frame, text="Export").grid(column=3, row=0)
        self.combo_frame = tk.Frame(self.button_frame)
        tk.Label(self.combo_frame, text="Pet Loads").grid(row=0, column=0)
        ttk.Combobox(self.combo_frame, width=25, values=(), state="readonly").grid(column=1, row=0)
        self.combo_frame.grid(column=2, row=0)
        self.button_frame.grid(column=0, row=2)


class Counters(tk.LabelFrame):
    def __init__(self, master):
        super().__init__(master, text="Counts")
        round_counted = tk.LabelFrame(self, text="Rounds")
        tk.Label(round_counted, text="0", background="white", foreground="black").pack(fill="both")
        round_counted.grid(column=0, row=0)
        primer_counter = tk.LabelFrame(self, text="Primer")
        tk.Label(primer_counter, text="100", background="white", foreground="black").pack(fill="both")
        primer_counter.grid(column=1, row=0)
        ttk.Button(self, text="Primer").grid(column=1, row=1)
        ttk.Button(self, text="Case").grid(column=0, row=1)


class Logo(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        candidates = (HERE / "GUI_Working" / "logo2.png", HERE / "logo2.png",
                      Path.cwd() / "GUI_Working" / "logo2.png", Path.cwd() / "logo2.png")
        for path in candidates:
            if path.is_file():
                try:
                    from PIL import Image, ImageTk
                    with Image.open(path) as image:
                        # Image.ANTIALIAS was removed from newer Pillow releases.
                        resampling = getattr(Image, "Resampling", Image)
                        self.render = ImageTk.PhotoImage(image.resize((337, 75), resampling.LANCZOS))
                    tk.Label(self, image=self.render).pack()
                    return
                except (ImportError, OSError, tk.TclError) as error:
                    print(f"Logo unavailable: {error}")
        # Preserve the original logo footprint if the file is unavailable.
        canvas = tk.Canvas(self, width=337, height=75, highlightthickness=0)
        canvas.create_text(168, 37, text="Original logo (logo2.png)", font=("TkDefaultFont", 12))
        canvas.pack()


class Powder(tk.LabelFrame):
    def __init__(self, master):
        super().__init__(master, text="Powder Level")
        tk.Label(self, text="50%").pack(side="bottom")
        bar = ttk.Progressbar(self, length=200, value=50)
        bar.pack(side="top")


class Cam_Control(tk.Frame):
    def __init__(self, master, cam1, cam2):
        super().__init__(master)
        ttk.Button(self, text="Cam 1", command=cam1).pack(side="left", padx=4, pady=4)
        ttk.Button(self, text="Cam 2", command=cam2).pack(side="left", padx=4, pady=4)


class Alarm(tk.LabelFrame):
    def __init__(self, master):
        super().__init__(master, text="Cautions")
        # Original colors and captions, frozen for display only.
        for name in ("Primers", "Binding", "Powder", "Case", "Bullets"):
            warning = ttk.LabelFrame(self, text=name)
            warning.pack(side="left")
            tk.Button(warning, text="Good", background="green", height=2,
                      width=5).pack(fill="both")


# Main application: preserve the original arrangement, without hardware logic.
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AMMMO Computer — Nostalgia (visual only)")
        self.first_frame = tk.Frame(self)
        tk.Label(self.first_frame, text="Welcome Rcmaveric, lets make some ammo!").pack(fill="both")
        self.first_frame.grid(column=0, row=0)
        self.middle_frame = tk.Frame(self)
        self.counter_box = Counters(self.middle_frame)
        self.counter_box.grid(column=0, row=0)
        self.picture = Logo(self.middle_frame)
        self.picture.grid(column=1, row=0)
        level = Powder(self.middle_frame)
        level.grid(column=3, row=0)
        self.cammy = Cam_Control(self.middle_frame, cam1=self.Cam1_Toggle, cam2=self.Cam2_Toggle)
        self.cammy.grid(column=0, row=1)
        self.calls = Alarm(self.middle_frame)
        self.calls.grid(column=1, row=1)
        self.silence_alarm = ttk.Button(self.middle_frame, text="Silence")
        self.silence_alarm.grid(column=3, row=1)
        self.middle_frame.grid(column=0, row=3)
        self.fourth_frame = tk.Frame(self)
        self.forms = FormBox(self.fourth_frame)
        self.forms.pack()
        self.fourth_frame.grid(column=0, row=4)
        self.menubar = MenuBar(self, add_remove=self.Pet_Loads_Log)
        self.config(menu=self.menubar)

    def Camera_Preview(self, title):
        window = tk.Toplevel(self)
        window.title(title)
        canvas = tk.Canvas(window, width=320, height=240, background="black", highlightthickness=0)
        canvas.create_text(160, 120, text="Camera disabled — visual preview", fill="white")
        canvas.pack()

    def Cam1_Toggle(self):
        self.Camera_Preview("Cam1")

    def Cam2_Toggle(self):
        self.Camera_Preview("Cam2")

    def Pet_Loads_Log(self):
        window = tk.Toplevel(self)
        Recipe_Editor(window, window=window, window_title="Load Editor")


def apply_theme():
    try:
        from ttkthemes import ThemedStyle
        style = ThemedStyle()
        style.set_theme("breeze")
        return style
    except (ImportError, tk.TclError, ValueError):
        style = ttk.Style()
        style.theme_use("clam")
        print("Breeze unavailable; using the built-in Clam theme.")
        return style


if __name__ == "__main__":
    app = App()
    style = apply_theme()
    app.mainloop()
