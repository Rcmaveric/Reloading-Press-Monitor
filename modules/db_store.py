"""Pure SQLite storage layer for the lean 3-table schema (zero UI imports).

Tables:
  1. `reloading_log`  — Load Data (bench recipes & batches)
  2. `range_sessions` — Range Data (1-to-many trips linked by `log_id`)
  3. `shots`          — Individual FPS readings (linked by `session_id`)

All velocity/ballistic summary stats (`chrono_rounds`, `low_velocity`,
`high_velocity`, `average_velocity`, `extreme_spread`, `standard_deviation`,
`muzzle_energy`, `power_factor`) are computed LIVE from `shots` + `bullet_weight`
so derived metrics can never drift out of sync with raw shot readings!
"""

import math
import shutil
import sqlite3
from pathlib import Path
from modules.db_config import (
    BENCH_COLUMNS,
    DB_PATH,
    EDITABLE_LOAD_COLUMNS,
    EDITABLE_RANGE_COLUMNS,
    LOAD_TABLE_COLUMNS,
    RANGE_TABLE_COLUMNS,
    SAMPLE_DB_PATH,
)

# =============================================================================
# CONNECTION, FIRST-RUN BOOTSTRAP & BALLISTIC CALCULATION HELPERS
# =============================================================================

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS reloading_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cartridge TEXT DEFAULT '',
    load_id TEXT DEFAULT '',
    bullet_diameter TEXT DEFAULT '',
    bullet_weight TEXT DEFAULT '',
    bullet_mfg TEXT DEFAULT '',
    bullet_type TEXT DEFAULT '',
    powder_weight TEXT DEFAULT '',
    powder_type TEXT DEFAULT '',
    powder_volume TEXT DEFAULT '',
    brass_mfg TEXT DEFAULT '',
    case_length TEXT DEFAULT '',
    overall_length TEXT DEFAULT '',
    primer TEXT DEFAULT '',
    date_loaded TEXT DEFAULT '',
    rounds_loaded TEXT DEFAULT '',
    comments TEXT DEFAULT '',
    is_favorite INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS range_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_id INTEGER NOT NULL,
    date_fired TEXT DEFAULT '',
    weapon TEXT DEFAULT '',
    ballistic_coeff TEXT DEFAULT '',
    temp TEXT DEFAULT '',
    bp TEXT DEFAULT '',
    altitude TEXT DEFAULT '',
    true_mv TEXT DEFAULT '',
    group_size TEXT DEFAULT '',
    range_comments TEXT DEFAULT '',
    group_photo TEXT DEFAULT '',
    FOREIGN KEY (log_id) REFERENCES reloading_log(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_range_sessions_log_id ON range_sessions(log_id);

CREATE TABLE IF NOT EXISTS shots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    shot_num INTEGER,
    fps REAL,
    ft_lbs REAL,
    power_factor REAL,
    FOREIGN KEY (session_id) REFERENCES range_sessions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_shots_session_id ON shots(session_id);

CREATE VIEW IF NOT EXISTS combined_log_view AS
SELECT
    l.id,
    l.is_favorite,
    l.cartridge,
    l.load_id,
    l.bullet_diameter,
    l.bullet_weight,
    l.bullet_mfg,
    l.bullet_type,
    l.powder_weight,
    l.powder_type,
    l.powder_volume,
    l.brass_mfg,
    l.case_length,
    l.overall_length,
    l.primer,
    l.date_loaded,
    l.rounds_loaded,
    l.comments,
    (SELECT COUNT(*) FROM range_sessions rs_cnt WHERE rs_cnt.log_id = l.id) AS session_count,
    rs.id AS session_id,
    COALESCE(rs.date_fired, '') AS date_fired,
    COALESCE(rs.weapon, '') AS weapon,
    COALESCE(rs.ballistic_coeff, '') AS ballistic_coeff,
    COALESCE(rs.temp, '') AS temp,
    COALESCE(rs.bp, '') AS bp,
    COALESCE(rs.altitude, '') AS altitude,
    COALESCE(rs.true_mv, '') AS true_mv,
    COALESCE(rs.group_size, '') AS group_size,
    COALESCE(rs.range_comments, '') AS range_comments,
    COALESCE(rs.group_photo, '') AS group_photo,
    (SELECT COUNT(*) FROM shots s WHERE s.session_id = rs.id) AS chrono_rounds,
    (
        SELECT COUNT(*)
        FROM shots s
        JOIN range_sessions rs_s ON rs_s.id = s.session_id
        WHERE rs_s.log_id = l.id
    ) AS shot_count
FROM reloading_log l
LEFT JOIN range_sessions rs
    ON rs.id = (
        SELECT MAX(id) FROM range_sessions WHERE log_id = l.id
    );

CREATE TABLE IF NOT EXISTS chrono_capture_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fps REAL NOT NULL,
    source TEXT DEFAULT 'manual',
    captured_at TEXT DEFAULT (datetime('now', 'localtime'))
);
"""


def ensure_database(db_path=DB_PATH, sample_db_path=SAMPLE_DB_PATH):
    """Ensure the working SQLite DB exists (seeds from sample DB on first run)."""
    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return target

    sample = Path(sample_db_path) if sample_db_path else None
    if sample is not None and sample.is_file():
        shutil.copy2(sample, target)
    else:
        with sqlite3.connect(target, timeout=5.0) as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()
    return target


def open_database(db_path=DB_PATH):
    """Open the SQLite database with dict-like rows, WAL mode, and foreign keys."""
    ensure_database(db_path)
    conn = sqlite3.connect(db_path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    # Cascades deletes: reloading_log -> range_sessions -> shots.
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def _parse_leading_float(text):
    """Extract numeric bullet weight from strings like '135', '130 G', '135gr'."""
    cleaned = str(text or "").strip()
    num_chars = []
    for ch in cleaned:
        if ch.isdigit() or ch == ".":
            num_chars.append(ch)
        elif num_chars:
            break
    try:
        return float("".join(num_chars)) if num_chars else 0.0
    except ValueError:
        return 0.0


def compute_ballistic_stats(fps_values, bullet_weight=""):
    """Compute live summary stats from shot FPS values + bullet weight (gr)."""
    if not fps_values:
        return {
            "chrono_rounds": "0",
            "low_velocity": "",
            "high_velocity": "",
            "average_velocity": "",
            "extreme_spread": "",
            "standard_deviation": "",
            "muzzle_energy": "",
            "power_factor": "",
        }
    low = min(fps_values)
    high = max(fps_values)
    avg = sum(fps_values) / len(fps_values)
    spread = high - low
    if len(fps_values) > 1:
        variance = sum((v - avg) ** 2 for v in fps_values) / (len(fps_values) - 1)
        std_dev = math.sqrt(variance)
    else:
        std_dev = 0.0

    bullet_wt = _parse_leading_float(bullet_weight)
    energy = (bullet_wt * avg * avg) / 450400.0 if bullet_wt > 0 else 0.0
    pf = (bullet_wt * avg) / 1000.0 if bullet_wt > 0 else 0.0
    return {
        "chrono_rounds": str(len(fps_values)),
        "low_velocity": f"{low:g}",
        "high_velocity": f"{high:g}",
        "average_velocity": f"{avg:.2f}".rstrip("0").rstrip("."),
        "extreme_spread": f"{spread:g}",
        "standard_deviation": f"{std_dev:.2f}",
        "muzzle_energy": f"{energy:.1f}" if bullet_wt > 0 else "",
        "power_factor": f"{pf:.1f}" if bullet_wt > 0 else "",
    }


def _fetch_fps_by_session(conn, session_ids):
    """Fetch {session_id: [fps, ...]} in one indexed query (avoids N+1 reads)."""
    valid_ids = [int(sid) for sid in session_ids if sid is not None]
    if not valid_ids:
        return {}
    placeholders = ", ".join("?" for _ in valid_ids)
    fps_map = {}
    for row in conn.execute(
        f"""
        SELECT session_id, fps
        FROM shots
        WHERE session_id IN ({placeholders}) AND fps IS NOT NULL
        ORDER BY session_id ASC, shot_num ASC, id ASC
        """,
        valid_ids,
    ):
        fps_map.setdefault(row["session_id"], []).append(row["fps"])
    return fps_map


# =============================================================================
# READ HELPERS
# =============================================================================


def fetch_cartridges(favorites_only=False, db_path=DB_PATH):
    """Return sorted unique cartridge names used to build sheet tabs/rails."""
    where_sql = (
        "WHERE cartridge != '' AND is_favorite = 1"
        if favorites_only
        else "WHERE cartridge != ''"
    )
    with open_database(db_path) as conn:
        rows = conn.execute(
            f"SELECT DISTINCT cartridge FROM reloading_log {where_sql} ORDER BY cartridge"
        ).fetchall()
    return [row["cartridge"] for row in rows]


def fetch_load_templates(cartridge=None, favorites_only=True, db_path=DB_PATH):
    """Return deduplicated Load Data templates (favorites first, newest first).

    Used by `entry_form.py` so picking an `ID / Group` prefills the New Entry
    form with a proven Pet Load recipe. Defaults to `favorites_only=True` and
    optionally filters to one cartridge.
    """
    clauses = ["TRIM(COALESCE(load_id, '')) != ''"]
    params = []
    if favorites_only:
        clauses.append("is_favorite = 1")
    if cartridge and cartridge != "All":
        clauses.append("cartridge = ?")
        params.append(cartridge)
    where_sql = f"WHERE {' AND '.join(clauses)}"
    col_sql = ", ".join(["id", "is_favorite"] + LOAD_TABLE_COLUMNS)
    with open_database(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT {col_sql}
            FROM reloading_log
            {where_sql}
            ORDER BY is_favorite DESC, id DESC
            """,
            params,
        ).fetchall()

    seen = set()
    templates = []
    for row in rows:
        row_dict = dict(row)
        row_dict["is_favorite"] = bool(row_dict["is_favorite"])
        key = (row_dict["cartridge"].strip(), row_dict["load_id"].strip())
        if key in seen:
            continue
        seen.add(key)
        templates.append(row_dict)
    return templates


def fetch_rows(cartridge=None, favorites_only=False, db_path=DB_PATH):
    """Fetch Load Data joined with latest Range Session + live computed shot stats."""
    clauses = []
    params = []
    if favorites_only:
        clauses.append("is_favorite = 1")
    if cartridge and cartridge != "All":
        clauses.append("cartridge = ?")
        params.append(cartridge)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    column_sql = ", ".join(
        ["id", "is_favorite", "session_id", "session_count", "shot_count"]
        + LOAD_TABLE_COLUMNS
        + RANGE_TABLE_COLUMNS
    )

    with open_database(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT {column_sql}
            FROM combined_log_view
            {where_sql}
            ORDER BY id DESC
            """,
            params,
        ).fetchall()
        fps_map = _fetch_fps_by_session(conn, [row["session_id"] for row in rows])

    result = []
    for row in rows:
        row_dict = dict(row)
        row_dict["is_favorite"] = bool(row_dict["is_favorite"])
        stats = compute_ballistic_stats(
            fps_map.get(row_dict["session_id"], []),
            row_dict.get("bullet_weight", ""),
        )
        row_dict.update(stats)
        result.append(row_dict)
    return result


def fetch_sessions_for_log(log_id, db_path=DB_PATH):
    """Return all range_sessions for one batch (newest first) w/ live stats."""
    col_sql = ", ".join(f"rs.{col}" for col in RANGE_TABLE_COLUMNS)
    with open_database(db_path) as conn:
        load_row = conn.execute(
            "SELECT bullet_weight FROM reloading_log WHERE id = ?",
            (int(log_id),),
        ).fetchone()
        bullet_wt = load_row["bullet_weight"] if load_row else ""
        rows = conn.execute(
            f"""
            SELECT rs.id, rs.log_id, {col_sql}, COUNT(s.id) AS shot_count
            FROM range_sessions rs
            LEFT JOIN shots s ON s.session_id = rs.id
            WHERE rs.log_id = ?
            GROUP BY rs.id
            ORDER BY rs.id DESC
            """,
            (int(log_id),),
        ).fetchall()
        fps_map = _fetch_fps_by_session(conn, [row["id"] for row in rows])

    result = []
    for row in rows:
        sess = dict(row)
        sess.update(compute_ballistic_stats(fps_map.get(sess["id"], []), bullet_wt))
        result.append(sess)
    return result


def _resolve_session_id(conn, log_id, session_id=None):
    """Return explicit session_id if given, else latest session ID for log_id."""
    if session_id is not None:
        return int(session_id)
    row = conn.execute(
        "SELECT MAX(id) FROM range_sessions WHERE log_id = ?",
        (int(log_id),),
    ).fetchone()
    return row[0] if row and row[0] is not None else None


def _ensure_session(conn, log_id, session_id=None):
    """Return existing session_id for a load, or create a blank session row."""
    resolved = _resolve_session_id(conn, log_id, session_id)
    if resolved is not None:
        return resolved
    cursor = conn.execute(
        "INSERT INTO range_sessions (log_id) VALUES (?)",
        (int(log_id),),
    )
    return cursor.lastrowid


def fetch_shots_for_log(log_id, session_id=None, db_path=DB_PATH):
    """Fetch individual shot rows for one range session (defaults to latest)."""
    with open_database(db_path) as conn:
        sid = _resolve_session_id(conn, log_id, session_id)
        if sid is None:
            return []
        rows = conn.execute(
            """
            SELECT id, session_id, shot_num, fps, ft_lbs, power_factor
            FROM shots
            WHERE session_id = ?
            ORDER BY shot_num ASC, id ASC
            """,
            (sid,),
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_stats(cartridge=None, favorites_only=False, db_path=DB_PATH):
    """Return (batches, total_rounds, unique_powders, favorite_count) for a view."""
    clauses = []
    params = []
    if favorites_only:
        clauses.append("is_favorite = 1")
    if cartridge and cartridge != "All":
        clauses.append("cartridge = ?")
        params.append(cartridge)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with open_database(db_path) as conn:
        row = conn.execute(
            f"""
            SELECT COUNT(*) AS batches,
                   CAST(ROUND(COALESCE(SUM(CAST(rounds_loaded AS REAL)), 0)) AS INTEGER) AS total_rounds,
                   COUNT(DISTINCT NULLIF(TRIM(powder_type), '')) AS powders,
                   SUM(CASE WHEN is_favorite = 1 THEN 1 ELSE 0 END) AS favs
            FROM reloading_log
            {where_sql}
            """,
            params,
        ).fetchone()
    return row["batches"], row["total_rounds"], row["powders"], row["favs"] or 0


# =============================================================================
# LOAD DATA WRITE HELPERS (`reloading_log`)
# =============================================================================


def update_cell(row_id, field, new_value, session_id=None, db_path=DB_PATH):
    """Save one edited grid cell to `reloading_log` or `range_sessions`."""
    if field == "is_favorite":
        with open_database(db_path) as conn:
            conn.execute(
                "UPDATE reloading_log SET is_favorite = ? WHERE id = ?",
                (1 if bool(new_value) else 0, int(row_id)),
            )
            conn.commit()
        return

    text_val = "" if new_value is None else str(new_value)
    if field in EDITABLE_LOAD_COLUMNS:
        with open_database(db_path) as conn:
            conn.execute(
                f"UPDATE reloading_log SET {field} = ? WHERE id = ?",
                (text_val, int(row_id)),
            )
            conn.commit()
        return

    if field in EDITABLE_RANGE_COLUMNS:
        with open_database(db_path) as conn:
            sid = _ensure_session(conn, row_id, session_id)
            conn.execute(
                f"UPDATE range_sessions SET {field} = ? WHERE id = ?",
                (text_val, sid),
            )
            conn.commit()


def set_favorite(row_ids, is_favorite, db_path=DB_PATH):
    """Set the is_favorite flag (1 or 0) on one or more Load Data batch IDs."""
    if not row_ids:
        return
    placeholders = ", ".join("?" for _ in row_ids)
    with open_database(db_path) as conn:
        conn.execute(
            f"UPDATE reloading_log SET is_favorite = ? WHERE id IN ({placeholders})",
            [1 if is_favorite else 0] + [int(row_id) for row_id in row_ids],
        )
        conn.commit()


def add_blank_row(cartridge, is_favorite=False, db_path=DB_PATH):
    """Insert an empty starter Load Data row pre-tagged with the active cartridge."""
    default_cartridge = "" if cartridge == "All" else cartridge
    with open_database(db_path) as conn:
        conn.execute(
            "INSERT INTO reloading_log (cartridge, is_favorite) VALUES (?, ?)",
            (default_cartridge, 1 if is_favorite else 0),
        )
        conn.commit()


def delete_rows(row_ids, db_path=DB_PATH):
    """Delete Load Data rows (cascades to linked range_sessions and shots)."""
    if not row_ids:
        return
    placeholders = ", ".join("?" for _ in row_ids)
    with open_database(db_path) as conn:
        conn.execute(
            f"DELETE FROM reloading_log WHERE id IN ({placeholders})",
            [int(row_id) for row_id in row_ids],
        )
        conn.commit()


def insert_record(record, db_path=DB_PATH):
    """Insert a complete New Entry dict into `reloading_log` (favorites off)."""
    cols = ["cartridge"] + [col[0] for col in BENCH_COLUMNS if col[0] != "cartridge"]
    values = [str(record.get(col, "") or "").strip() for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    column_sql = ", ".join(cols)
    with open_database(db_path) as conn:
        conn.execute(
            f"INSERT INTO reloading_log ({column_sql}, is_favorite) VALUES ({placeholders}, 0)",
            values,
        )
        conn.commit()


# =============================================================================
# RANGE SESSION WRITE HELPERS (`range_sessions`)
# =============================================================================


def create_range_session(log_id, values=None, db_path=DB_PATH):
    """Create a brand-new range trip linked to `log_id` and return `session_id`."""
    safe_items = [
        (col, "" if val is None else str(val).strip())
        for col, val in (values or {}).items()
        if col in EDITABLE_RANGE_COLUMNS
    ]
    cols = ["log_id"] + [col for col, _ in safe_items]
    params = [int(log_id)] + [val for _, val in safe_items]
    placeholders = ", ".join("?" for _ in cols)
    col_sql = ", ".join(cols)
    with open_database(db_path) as conn:
        cursor = conn.execute(
            f"INSERT INTO range_sessions ({col_sql}) VALUES ({placeholders})",
            params,
        )
        conn.commit()
        return cursor.lastrowid


def delete_session(session_id, db_path=DB_PATH):
    """Delete one range session (and cascade its shots), keeping Load Data."""
    with open_database(db_path) as conn:
        conn.execute("DELETE FROM range_sessions WHERE id = ?", (int(session_id),))
        conn.commit()


def update_range_info(log_id, values, session_id=None, db_path=DB_PATH):
    """Update range metadata fields on `session_id` (or latest/new for `log_id`)."""
    safe_items = [
        (col, "" if val is None else str(val).strip())
        for col, val in values.items()
        if col in EDITABLE_RANGE_COLUMNS
    ]
    if not safe_items:
        return None
    set_sql = ", ".join(f"{col} = ?" for col, _ in safe_items)
    with open_database(db_path) as conn:
        sid = _ensure_session(conn, log_id, session_id)
        params = [val for _, val in safe_items] + [sid]
        conn.execute(f"UPDATE range_sessions SET {set_sql} WHERE id = ?", params)
        conn.commit()
        return sid


# =============================================================================
# INDIVIDUAL SHOTS (`shots`)
# =============================================================================


def add_shot(log_id, fps, session_id=None, db_path=DB_PATH):
    """Add one FPS shot to a session (creating one if needed), return session_id."""
    fps_val = float(fps)
    with open_database(db_path) as conn:
        sid = _ensure_session(conn, log_id, session_id)
        row = conn.execute(
            "SELECT bullet_weight FROM reloading_log WHERE id = ?",
            (int(log_id),),
        ).fetchone()
        bullet_wt = _parse_leading_float(row["bullet_weight"] if row else "")
        next_num = (
            conn.execute(
                "SELECT COALESCE(MAX(shot_num), 0) + 1 FROM shots WHERE session_id = ?",
                (sid,),
            ).fetchone()[0]
        )
        # Standard ballistic formulas (grains & fps):
        #   FT-LBS = (weight_gr * fps^2) / 450400
        #   PF     = (weight_gr * fps) / 1000
        ft_lbs = round((bullet_wt * fps_val * fps_val) / 450400.0, 2) if bullet_wt > 0 else 0.0
        power_factor = round((bullet_wt * fps_val) / 1000.0, 2) if bullet_wt > 0 else 0.0
        conn.execute(
            """
            INSERT INTO shots (session_id, shot_num, fps, ft_lbs, power_factor)
            VALUES (?, ?, ?, ?, ?)
            """,
            (sid, int(next_num), fps_val, ft_lbs, power_factor),
        )
        conn.commit()
    return sid


def delete_shot(shot_id, log_id=None, session_id=None, db_path=DB_PATH):
    """Delete one shot row (stats recompute dynamically on next read)."""
    with open_database(db_path) as conn:
        conn.execute("DELETE FROM shots WHERE id = ?", (int(shot_id),))
        conn.commit()


# =============================================================================
# CHRONOGRAPH CAPTURE QUEUE (`chrono_capture_queue`)
# Durable staging inbox for incoming chrono readings before assigning to a load
# =============================================================================


def _ensure_chrono_queue_table(conn):
    """Create the staging table lazily if it doesn't exist yet."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chrono_capture_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fps REAL NOT NULL,
            source TEXT DEFAULT 'manual',
            captured_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
        """
    )


def fetch_chrono_queue(db_path=DB_PATH):
    """Return all pending captured chronograph readings (oldest first)."""
    with open_database(db_path) as conn:
        _ensure_chrono_queue_table(conn)
        rows = conn.execute(
            "SELECT id, fps, source, captured_at FROM chrono_capture_queue ORDER BY id ASC"
        ).fetchall()
    return [dict(row) for row in rows]


def queue_chrono_shots(fps_values, source="manual", db_path=DB_PATH):
    """Append one or more captured FPS readings into the staging queue."""
    clean = [float(v) for v in fps_values if float(v) > 0]
    if not clean:
        return 0
    with open_database(db_path) as conn:
        _ensure_chrono_queue_table(conn)
        conn.executemany(
            "INSERT INTO chrono_capture_queue (fps, source) VALUES (?, ?)",
            [(fps_val, str(source)) for fps_val in clean],
        )
        conn.commit()
    return len(clean)


def delete_chrono_queue_items(item_ids, db_path=DB_PATH):
    """Remove selected (used or erroneous) readings from the capture queue."""
    if not item_ids:
        return
    placeholders = ", ".join("?" for _ in item_ids)
    with open_database(db_path) as conn:
        _ensure_chrono_queue_table(conn)
        conn.execute(
            f"DELETE FROM chrono_capture_queue WHERE id IN ({placeholders})",
            [int(item_id) for item_id in item_ids],
        )
        conn.commit()


def clear_chrono_queue(db_path=DB_PATH):
    """Empty the entire chronograph capture queue."""
    with open_database(db_path) as conn:
        _ensure_chrono_queue_table(conn)
        conn.execute("DELETE FROM chrono_capture_queue")
        conn.commit()
