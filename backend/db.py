"""SQLite WAL persistence for AapdaDrill.

Append-only ``drill_audit`` and ``beta_telemetry`` rows are never updated or
deleted by the New Drill session switcher. SOP verification uses SHA-256 rule
hashes inside ``BEGIN IMMEDIATE`` transactions to close TOCTOU races.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  rotated_from TEXT
);

CREATE TABLE IF NOT EXISTS posters (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  title TEXT NOT NULL,
  language_code TEXT NOT NULL DEFAULT 'en-IN',
  source_image_url TEXT,
  source_filename TEXT,
  status TEXT NOT NULL DEFAULT 'UNVERIFIED',
  hazards_json TEXT NOT NULL DEFAULT '[]',
  critical_dos_json TEXT NOT NULL DEFAULT '[]',
  critical_donts_json TEXT NOT NULL DEFAULT '[]',
  bbox_regions_json TEXT NOT NULL DEFAULT '[]',
  negation_warnings_json TEXT NOT NULL DEFAULT '[]',
  rule_hash TEXT,
  verified_by TEXT,
  extract_meta_json TEXT NOT NULL DEFAULT '{}',
  audio_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS drill_runs (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  poster_id TEXT,
  drill_id TEXT,
  rule_hash_at_start TEXT NOT NULL,
  response_time_ms INTEGER,
  raw_transcript TEXT,
  cleaned_text TEXT,
  backtrack_diff_json TEXT,
  action_chosen TEXT,
  deterministic_block_hit INTEGER NOT NULL DEFAULT 0,
  prism_choice TEXT,
  prism_prob REAL,
  verdict TEXT,
  mode_used TEXT NOT NULL DEFAULT 'OFFLINE_FALLBACK',
  debrief_text TEXT,
  debrief_audio_url TEXT,
  created_at TEXT NOT NULL,
  submitted_at TEXT
);

CREATE TABLE IF NOT EXISTS drill_audit (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT,
  poster_id TEXT,
  session_id TEXT,
  actor_role TEXT NOT NULL,
  event_type TEXT NOT NULL,
  rule_hash_checked TEXT,
  prev_state TEXT,
  new_state TEXT,
  detail_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS beta_telemetry (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  model_slot TEXT NOT NULL,
  speaker_id TEXT,
  language_code TEXT,
  prompt_text TEXT,
  tags_used TEXT,
  attempt_num INTEGER,
  cough_audible_detected INTEGER,
  raw_peak_dbfs REAL,
  raw_clipped_samples INTEGER,
  mastered_lufs REAL,
  mastered_peak_dbtp REAL,
  ttfa_ms REAL,
  request_id TEXT,
  warnings_json TEXT,
  dictate_degraded TEXT,
  extra_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_run ON drill_audit(run_id);
CREATE INDEX IF NOT EXISTS idx_audit_poster ON drill_audit(poster_id);
CREATE INDEX IF NOT EXISTS idx_runs_session ON drill_runs(session_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_slot ON beta_telemetry(model_slot);
"""

POSTER_JSON_FIELDS = (
    "hazards_json",
    "critical_dos_json",
    "critical_donts_json",
    "bbox_regions_json",
    "negation_warnings_json",
    "extract_meta_json",
    "audio_json",
)
RUN_JSON_FIELDS = ("backtrack_diff_json",)


class ConflictError(Exception):
    """Raised for TOCTOU stale rule hashes, unverified posters, or duplicate submits."""


class NotFoundError(Exception):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


def init_db(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
    finally:
        conn.close()


def _decode_row(row: sqlite3.Row | None, json_fields: tuple[str, ...]) -> dict[str, Any] | None:
    if row is None:
        return None
    data = dict(row)
    for field in json_fields:
        if field in data:
            raw = data.pop(field)
            key = field[: -len("_json")]
            try:
                data[key] = json.loads(raw) if raw else None
            except (TypeError, ValueError):
                data[key] = None
    return data


def create_session(conn: sqlite3.Connection, rotated_from: str | None = None) -> str:
    session_id = uuid.uuid4().hex
    conn.execute(
        "INSERT INTO sessions (id, created_at, rotated_from) VALUES (?, ?, ?)",
        (session_id, utc_now(), rotated_from),
    )
    return session_id


def insert_audit(
    conn: sqlite3.Connection,
    *,
    actor_role: str,
    event_type: str,
    run_id: str | None = None,
    poster_id: str | None = None,
    session_id: str | None = None,
    rule_hash_checked: str | None = None,
    prev_state: str | None = None,
    new_state: str | None = None,
    detail: dict[str, Any] | None = None,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO drill_audit
          (run_id, poster_id, session_id, actor_role, event_type, rule_hash_checked,
           prev_state, new_state, detail_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id,
            poster_id,
            session_id,
            actor_role,
            event_type,
            rule_hash_checked,
            prev_state,
            new_state,
            json.dumps(detail or {}, ensure_ascii=False),
            utc_now(),
        ),
    )
    return int(cur.lastrowid)


def insert_telemetry(conn: sqlite3.Connection, **fields: Any) -> int:
    allowed = {
        "model_slot",
        "speaker_id",
        "language_code",
        "prompt_text",
        "tags_used",
        "attempt_num",
        "cough_audible_detected",
        "raw_peak_dbfs",
        "raw_clipped_samples",
        "mastered_lufs",
        "mastered_peak_dbtp",
        "ttfa_ms",
        "request_id",
        "warnings_json",
        "dictate_degraded",
        "extra_json",
    }
    values = {k: v for k, v in fields.items() if k in allowed}
    values.setdefault("model_slot", "latest_tts")
    if isinstance(values.get("warnings_json"), (list, dict)):
        values["warnings_json"] = json.dumps(values["warnings_json"], ensure_ascii=False)
    if isinstance(values.get("extra_json"), (list, dict)):
        values["extra_json"] = json.dumps(values["extra_json"], ensure_ascii=False)
    columns = ", ".join(values.keys()) + ", created_at"
    placeholders = ", ".join(["?"] * len(values)) + ", ?"
    cur = conn.execute(
        f"INSERT INTO beta_telemetry ({columns}) VALUES ({placeholders})",
        [*values.values(), utc_now()],
    )
    return int(cur.lastrowid)


def insert_poster(conn: sqlite3.Connection, poster: dict[str, Any]) -> dict[str, Any]:
    now = utc_now()
    conn.execute(
        """
        INSERT INTO posters
          (id, session_id, title, language_code, source_image_url, source_filename, status,
           hazards_json, critical_dos_json, critical_donts_json, bbox_regions_json,
           negation_warnings_json, rule_hash, verified_by, extract_meta_json, audio_json,
           created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            poster["id"],
            poster["session_id"],
            poster["title"],
            poster.get("language_code", "en-IN"),
            poster.get("source_image_url"),
            poster.get("source_filename"),
            poster.get("status", "UNVERIFIED"),
            json.dumps(poster.get("hazards", []), ensure_ascii=False),
            json.dumps(poster.get("critical_dos", []), ensure_ascii=False),
            json.dumps(poster.get("critical_donts", []), ensure_ascii=False),
            json.dumps(poster.get("bbox_regions", []), ensure_ascii=False),
            json.dumps(poster.get("negation_warnings", []), ensure_ascii=False),
            poster.get("rule_hash"),
            poster.get("verified_by"),
            json.dumps(poster.get("extract_meta", {}), ensure_ascii=False),
            json.dumps(poster.get("audio", {}), ensure_ascii=False),
            now,
            now,
        ),
    )
    result = get_poster(conn, poster["id"])
    assert result is not None
    return result


def get_poster(conn: sqlite3.Connection, poster_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM posters WHERE id = ?", (poster_id,)).fetchone()
    return _decode_row(row, POSTER_JSON_FIELDS)


def import_poster(conn: sqlite3.Connection, poster: dict[str, Any]) -> dict[str, Any] | None:
    existing = get_poster(conn, poster["id"])
    if existing is not None:
        return existing
    if not poster.get("id") or not poster.get("session_id") or not poster.get("title"):
        return None
    return insert_poster(conn, poster)


def update_poster(conn: sqlite3.Connection, poster_id: str, **fields: Any) -> dict[str, Any]:
    mapping = {
        "title": "title",
        "language_code": "language_code",
        "status": "status",
        "hazards": "hazards_json",
        "critical_dos": "critical_dos_json",
        "critical_donts": "critical_donts_json",
        "bbox_regions": "bbox_regions_json",
        "negation_warnings": "negation_warnings_json",
        "rule_hash": "rule_hash",
        "verified_by": "verified_by",
        "extract_meta": "extract_meta_json",
        "audio": "audio_json",
        "source_image_url": "source_image_url",
    }
    sets: list[str] = []
    values: list[Any] = []
    for key, value in fields.items():
        column = mapping.get(key)
        if column is None:
            continue
        if column.endswith("_json"):
            value = json.dumps(value, ensure_ascii=False)
        sets.append(f"{column} = ?")
        values.append(value)
    if not sets:
        result = get_poster(conn, poster_id)
        if result is None:
            raise NotFoundError(poster_id)
        return result
    sets.append("updated_at = ?")
    values.append(utc_now())
    values.append(poster_id)
    cur = conn.execute(f"UPDATE posters SET {', '.join(sets)} WHERE id = ?", values)
    if cur.rowcount == 0:
        raise NotFoundError(poster_id)
    result = get_poster(conn, poster_id)
    assert result is not None
    return result


def create_run(
    conn: sqlite3.Connection,
    *,
    session_id: str,
    rule_hash_at_start: str,
    poster_id: str | None = None,
    drill_id: str | None = None,
) -> dict[str, Any]:
    run_id = uuid.uuid4().hex
    conn.execute(
        """
        INSERT INTO drill_runs
          (id, session_id, poster_id, drill_id, rule_hash_at_start, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (run_id, session_id, poster_id, drill_id, rule_hash_at_start, utc_now()),
    )
    result = get_run(conn, run_id)
    assert result is not None
    return result


def get_run(conn: sqlite3.Connection, run_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM drill_runs WHERE id = ?", (run_id,)).fetchone()
    return _decode_row(row, RUN_JSON_FIELDS)


def import_run(conn: sqlite3.Connection, run: dict[str, Any]) -> dict[str, Any] | None:
    existing = get_run(conn, run["id"])
    if existing is not None:
        return existing
    if not run.get("id") or not run.get("session_id") or not run.get("rule_hash_at_start"):
        return None
    conn.execute(
        """
        INSERT OR IGNORE INTO drill_runs
          (id, session_id, poster_id, drill_id, rule_hash_at_start, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            run["id"],
            run["session_id"],
            run.get("poster_id"),
            run.get("drill_id"),
            run["rule_hash_at_start"],
            run.get("created_at") or utc_now(),
        ),
    )
    conn.commit()
    return get_run(conn, run["id"])


def submit_run_atomic(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    expected_rule_hash: str,
    current_rule_hash: str,
    update_fields: dict[str, Any],
    audit: dict[str, Any],
) -> dict[str, Any]:
    """Atomically verify TOCTOU hash + unused turn, then commit verdict and audit."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute("SELECT * FROM drill_runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise NotFoundError(run_id)
        if row["submitted_at"] is not None:
            raise ConflictError("duplicate_submit")
        if row["rule_hash_at_start"] != expected_rule_hash:
            raise ConflictError("stale_rule_hash")
        if row["rule_hash_at_start"] != current_rule_hash:
            raise ConflictError("stale_rule_hash")
        fields = dict(update_fields)
        fields["submitted_at"] = utc_now()
        if "backtrack_diff" in fields:
            fields["backtrack_diff_json"] = json.dumps(fields.pop("backtrack_diff"), ensure_ascii=False)
        sets = ", ".join(f"{key} = ?" for key in fields)
        values = list(fields.values())
        cur = conn.execute(
            f"UPDATE drill_runs SET {sets} WHERE id = ? AND submitted_at IS NULL",
            [*values, run_id],
        )
        if cur.rowcount != 1:
            raise ConflictError("duplicate_submit")
        insert_audit(
            conn,
            run_id=run_id,
            poster_id=audit.get("poster_id"),
            session_id=audit.get("session_id"),
            actor_role=audit.get("actor_role", "trainee"),
            event_type=audit.get("event_type", "DRILL_SUBMITTED"),
            rule_hash_checked=current_rule_hash,
            prev_state=audit.get("prev_state", "IN_PROGRESS"),
            new_state=audit.get("new_state"),
            detail=audit.get("detail"),
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    result = get_run(conn, run_id)
    assert result is not None
    return result


def mark_timeout_atomic(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    expected_rule_hash: str,
    current_rule_hash: str,
    debrief_text: str | None = None,
) -> dict[str, Any]:
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute("SELECT * FROM drill_runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise NotFoundError(run_id)
        if row["submitted_at"] is not None:
            raise ConflictError("duplicate_submit")
        if row["rule_hash_at_start"] != expected_rule_hash or row["rule_hash_at_start"] != current_rule_hash:
            raise ConflictError("stale_rule_hash")
        conn.execute(
            """
            UPDATE drill_runs
            SET verdict = 'TIMED_OUT', debrief_text = ?, submitted_at = ?
            WHERE id = ? AND submitted_at IS NULL
            """,
            (debrief_text, utc_now(), run_id),
        )
        insert_audit(
            conn,
            run_id=run_id,
            poster_id=row["poster_id"],
            session_id=row["session_id"],
            actor_role="trainee",
            event_type="DRILL_TIMED_OUT",
            rule_hash_checked=current_rule_hash,
            prev_state="IN_PROGRESS",
            new_state="TIMED_OUT",
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    result = get_run(conn, run_id)
    assert result is not None
    return result


def list_audit(conn: sqlite3.Connection, limit: int = 100) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM drill_audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["detail"] = json.loads(item.pop("detail_json") or "{}")
        except ValueError:
            item["detail"] = {}
        result.append(item)
    return result


def list_telemetry(conn: sqlite3.Connection, limit: int = 300) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM beta_telemetry ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        for key in ("warnings_json", "extra_json"):
            raw = item.pop(key, None)
            try:
                item[key[:-5]] = json.loads(raw) if raw else None
            except ValueError:
                item[key[:-5]] = None
        result.append(item)
    return result


def list_runs(conn: sqlite3.Connection, limit: int = 100) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM drill_runs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return [_decode_row(row, RUN_JSON_FIELDS) or {} for row in rows]


def count_rows(conn: sqlite3.Connection, table: str) -> int:
    if table not in {"posters", "drill_runs", "drill_audit", "beta_telemetry", "sessions"}:
        raise ValueError(table)
    row = conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()
    return int(row["n"]) if row else 0
