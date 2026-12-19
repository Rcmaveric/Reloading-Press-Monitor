# NiceGUI Lab

Run the application and integration tests from the `NiceGUI_Lab` directory.

## Launch commands

| Program | Command | Default port |
| --- | --- | --- |
| Personal GUI entry point | `python3 main.py` | 8081 |
| Collaborative electronics inventory GUI | `python3 main_colab.py` | 8081 |
| Spreadsheet integration test | `python3 -m tests.spreadsheet_test` | 8084 |
| Status indicator test | `python3 -m tests.status_test` | 8085 |
| Slider card test (simulation) | `python3 -m tests.slider_test` | 8086 |
| Settings dialog test | `python3 -m tests.settings_test` | 8087 |

Use the Python interpreter containing your NiceGUI installation. On HB2 this may be `~/.venvs/gui-lab/bin/python` instead of `python3`.

## Application entry points

`main.py` is the owner's independent entry point. `main_colab.py` is the collaborative general-purpose electronics inventory example, using `data/inventory.csv` and `data/spares.csv`. The collaborative entry point now supports local display preferences. The independent entry point continues to use the default shared widget layout and menu. The two entry points share reusable modules, assets, and the sample data unless configured otherwise; changes to shared modules or CSV files may affect both. Stop one main GUI before starting the other because both initially use port 8081.

## Collaborative GUI settings

In `main_colab.py`, open File > Settings. The dialog controls the dashboard
heading and browser title, logo image, camera mode, independent sliders, counter
and test-count button, status indicators, level card, input form, and optional
Spare Parts and Inventory tabs. The Dashboard tab always remains available.

Preferences are saved in `data/settings_colab.json` (ignored by Git), separate
from the settings test file. Save & Reload rebuilds the current browser page.
Save alone writes the preferences for the next page load. Display changes do not
edit the inventory files, and hiding an editor tab does not disable saving a
record from the visible form. Other connected browsers load the saved preferences
when they refresh. Unsaved UI edits are not preserved during a reload.

The Disabled camera mode removes camera cards without hiding sliders. Placeholder
mode displays the two existing sample cards. Enabled mode displays an unavailable
message until live camera support is implemented. Sliders and indicator widgets
remain local UI demonstrations, with no new device connections.

## Slider card test

The slider test creates two independent UI-only percentage cards. Each has its own label, vertical slider, readout and enable switch. Turning a card off disables its slider but preserves its displayed value. The test is local-only and does not connect to hardware or external services.

## Settings dialog test

Open File > Settings to edit the application name, logo image, camera display mode, dashboard visibility and the two optional tabs. Save writes local preferences to `data/settings_test.json`; Save & Reload also reloads the test page so the changes take effect. Restore defaults edits the dialog only until saved. Cancel does not write preferences. The generated settings file is ignored by Git. The test uses a separate settings file and does not change the collaborative GUI preferences or inventory data; live camera display is not implemented.

### Custom logos

Drop an image into `assets/` with a filename beginning with `logo`, for example
`logo_workshop.png`. Supported formats: PNG, JPG, JPEG and WebP. Reopen File >
Settings to refresh the available choices, select the image, then click Save &
Reload to preview it. The default is `logo.png`; existing settings without a
logo preference automatically use that default. The Logo checkbox still controls
visibility. If a selected file goes missing, the GUI displays an unavailable
message instead of a broken image.

For the dashboard's 320 CSS-pixel logo width, use source images at least 640 pixels
wide for a sharp display at 2x pixel density (e.g. 640 × 640 for a square logo or
640 × 320 for a wide logo). This is a quality recommendation, not a file-size
restriction. Keep the original aspect ratio; use a transparent PNG if you want
the dashboard background to show through. No upload dialog is required.

## Why use Python -m?

The `-m` flag runs a module by its dotted Python name, rather than by its file path. For example, `tests.spreadsheet_test` refers to `tests/spreadsheet_test.py`. The empty `tests/__init__.py` makes the tests folder a regular Python package.

Run these commands from `NiceGUI_Lab`, rather than from inside `tests/`. This lets Python find the sibling `modules/` package and keeps relative paths such as `data/inventory.csv` and `assets/logo2.png` valid. Do not use `python3 tests/spreadsheet_test.py` in place of the -m command.

The spreadsheet test preserves its original Python arguments using `sys.orig_argv` (Python 3.10+) when restarting; this keeps the `-m` flag intact.

## Directory layout

- `modules/`: reusable Python UI modules
- `assets/`: GUI images
- `data/`: electronics inventory CSV files
- `tests/`: interactive integration test programs
- `experiments/`: independent learning and prototype scripts

The spreadsheet test and collaborative GUI use the same sample CSV files. The personal entry point initially uses those same files too. Test saves can change those files; check `git status` before committing. Run the independent experiments from their own directory when they rely on files there.
