# Archived GUIs

These earlier prototypes are kept strictly for historical reference to show how the project evolved. They are **no longer actively developed**.

- **`1_GUIZero/`:** First prototype built with `guizero`. Static layout only — no live OpenCV camera integration, so development moved on to Tkinter.
- **`2_Tkinter/`:** Direct port of the `guizero` layout into Tkinter.
- **`3_Tkinter_Classes/` (`3_1_Class_TK_GUI.py`):** Class-based Tkinter rewrite with working form logging, recipe CSV editor, dual USB cameras, counters, vibrators, low-primer/case/bullet/binding alerts, and silence/reset controls. Replaced by the web-based **NiceGUI** app at the repository root so any tablet, phone, or computer can connect over the network.
  - `3_2_Reloading_Log.csv`: Sample log CSV used by the archived Tkinter app.
  - `3_3_Cartridge_Recipe.csv`: Sample recipe CSV used by the archived Tkinter app.
- **`NiceGUI_V1/`:** Pre-SQLite NiceGUI V1 release (`main.py`, `csv_editor.py`, `inventory_form.py`) that logged batches to flat CSV files (`Reloading_Log.csv` and `Cartridge_Recipe.csv`, included here as clean sample exports generated from published reference data). Superseded by the shared WAL-mode SQLite suite (`main.py`, `database_buddy.py`, `range_buddy.py`).
