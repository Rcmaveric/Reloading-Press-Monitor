# NiceGUI Lab

Run the application and integration tests from the `NiceGUI_Lab` directory.

## Launch commands

| Program | Command | Default port |
| --- | --- | --- |
| Main GUI | `python3 main.py` | 8081 |
| Spreadsheet integration test | `python3 -m tests.spreadsheet_test` | 8084 |
| Status indicator test | `python3 -m tests.status_test` | 8085 |

Use the Python interpreter containing your NiceGUI installation. On HB2 this may be `~/.venvs/gui-lab/bin/python` instead of `python3`.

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

The spreadsheet test and main GUI use the same sample CSV files. Test saves can change those files; check `git status` before committing. Run the independent experiments from their own directory when they rely on files there.
