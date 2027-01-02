"""Shared paths, table schemas, and column definitions for the lean 3-table suite.

Schema (normalized — zero redundant derived velocity columns!):
  1. `reloading_log`  — Load Data (bench recipes & batches; PK `id`)
  2. `range_sessions` — Range Data (1-to-many trips linked by `log_id`)
  3. `shots`          — Individual FPS readings (linked by `session_id`)
  +  `combined_log_view` — SQLite VIEW joining loads with their latest session

Computed live in Python from `shots` + `bullet_weight`:
  `chrono_rounds`, `low_velocity`, `high_velocity`, `average_velocity`,
  `extreme_spread`, `standard_deviation`, `muzzle_energy`, `power_factor`.

Imported by Press Monitor (`main.py`, :8081), Database Buddy
(`database_buddy.py`, :8082), and Range Buddy (`range_buddy.py`, :8083).
"""

from pathlib import Path

# =============================================================================
# PATHS
# =============================================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
DB_PATH = DATA_DIR / "reloading.db"
SAMPLE_DB_PATH = DATA_DIR / "sample_reloading.db"
PHOTOS_DIR = DATA_DIR / "group_photos"

# =============================================================================
# TABLE COLUMN WHITELISTS (WRITABLE DB COLUMNS ONLY)
# =============================================================================

LOAD_TABLE_COLUMNS = [
    "cartridge",
    "load_id",
    "bullet_diameter",
    "bullet_weight",
    "bullet_mfg",
    "bullet_type",
    "powder_weight",
    "powder_type",
    "powder_volume",
    "brass_mfg",
    "case_length",
    "overall_length",
    "primer",
    "date_loaded",
    "rounds_loaded",
    "comments",
]

RANGE_TABLE_COLUMNS = [
    "date_fired",
    "weapon",
    "ballistic_coeff",
    "temp",
    "bp",
    "altitude",
    "true_mv",
    "group_size",
    "range_comments",
    "group_photo",
]

# Derived metrics computed dynamically from `shots` + `bullet_weight` (read-only)
COMPUTED_RANGE_COLUMNS = [
    "chrono_rounds",
    "high_velocity",
    "low_velocity",
    "average_velocity",
    "extreme_spread",
    "standard_deviation",
    "muzzle_energy",
    "power_factor",
]

EDITABLE_LOAD_COLUMNS = set(LOAD_TABLE_COLUMNS)
EDITABLE_RANGE_COLUMNS = set(RANGE_TABLE_COLUMNS)
EDITABLE_COLUMNS = EDITABLE_LOAD_COLUMNS | EDITABLE_RANGE_COLUMNS

# =============================================================================
# UI GRID COLUMN DEFINITIONS
# Each tuple is: (column_name, ui_header_label, pixel_width)
# =============================================================================

BENCH_COLUMNS = [
    ("cartridge", "Cartridge", 95),
    ("load_id", "ID / Group", 115),
    ("bullet_diameter", "Bullet Dia", 100),
    ("bullet_weight", "Bullet Wt", 95),
    ("bullet_mfg", "Bullet Mfg", 115),
    ("bullet_type", "Bullet Type", 125),
    ("powder_weight", "Powder Wt", 100),
    ("powder_type", "Powder", 120),
    ("powder_volume", "Volume", 85),
    ("brass_mfg", "Brass", 105),
    ("case_length", "Case Len", 95),
    ("overall_length", "OAL", 85),
    ("primer", "Primer", 80),
    ("date_loaded", "Date Loaded", 115),
    ("rounds_loaded", "Rounds", 85),
    ("comments", "Bench Notes", 220),
]

RANGE_COLUMNS = [
    ("cartridge", "Cartridge", 95),
    ("load_id", "ID / Group", 110),
    ("bullet_weight", "Bullet Wt", 90),
    ("bullet_type", "Bullet Type", 115),
    ("powder_weight", "Powder Wt", 95),
    ("powder_type", "Powder", 115),
    ("date_fired", "Date Fired", 115),
    ("temp", "Temp", 85),
    ("weapon", "Weapon", 120),
    ("high_velocity", "High Vel", 95),
    ("low_velocity", "Low Vel", 95),
    ("average_velocity", "Avg Vel", 95),
    ("extreme_spread", "ES", 75),
    ("standard_deviation", "SD", 75),
    ("group_size", "Group (in)", 100),
    ("muzzle_energy", "Energy", 90),
    ("range_comments", "Range Notes", 230),
    ("group_photo", "Photo File", 150),
]

# Extra stored/computed columns shown in View All & Load Reports
EXTRA_REPORT_COLUMNS = [
    "chrono_rounds",
    "ballistic_coeff",
    "temp",
    "bp",
    "altitude",
    "true_mv",
    "power_factor",
]

ALL_STORED_COLUMNS = list(dict.fromkeys(LOAD_TABLE_COLUMNS + RANGE_TABLE_COLUMNS))
ALL_COLUMNS = list(
    dict.fromkeys(
        [col[0] for col in BENCH_COLUMNS]
        + [col[0] for col in RANGE_COLUMNS]
        + EXTRA_REPORT_COLUMNS
    )
)

_EXTRA_LABELS = {
    "chrono_rounds": ("Shots (Trip)", 95),
    "ballistic_coeff": ("BC", 75),
    "temp": ("Temp", 85),
    "bp": ("BP", 95),
    "altitude": ("Altitude", 85),
    "true_mv": ("TrueMV", 90),
    "power_factor": ("PF", 75),
}
_COL_BY_NAME = {col[0]: col for col in BENCH_COLUMNS + RANGE_COLUMNS}
FULL_COLUMNS = [
    _COL_BY_NAME[name] if name in _COL_BY_NAME else (name, *_EXTRA_LABELS[name])
    for name in ALL_COLUMNS
]

# Editable fields inside Range Entry forms (updates one `range_sessions` row)
RANGE_FORM_FIELDS = [
    ("date_fired", "Date Fired", "date"),
    ("weapon", "Weapon", "text"),
    ("ballistic_coeff", "BC", "text"),
    ("temp", "Temp", "text"),
    ("bp", "BP", "text"),
    ("altitude", "Altitude", "text"),
    ("true_mv", "TrueMV", "text"),
    ("group_size", "Group (in)", "text"),
    ("group_photo", "Photo File", "text"),
    ("range_comments", "Range Notes", "wide"),
]
