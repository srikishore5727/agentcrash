"""Tiny, thread-safe SQLite store. No external services, no cost."""

import json
import sqlite3
import threading
from contextlib import contextmanager

from .config import DB_PATH, REDACT_SECRETS

_LOCK = threading.RLock()

# Shared breakpoint configuration. Both the built-in lab and remote agents
# consult this, so the developer sets breakpoints in one place.
BREAKPOINTS = {"steps": set(), "tools": set()}

SECRET_KEYS = {
    "api_key", "apikey", "authorization", "password", "passwd",
    "secret", "token", "access_token", "refresh_token", "private_key",
    "client_secret",
}


def _redact(value):
    """Remove common secrets before anything is written to disk."""
    if isinstance(value, dict):
        return {
            key: ("***REDACTED***" if str(key).lower() in SECRET_KEYS else _redact(val))
            for key, val in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    return value


def safe(value):
    return _redact(value) if REDACT_SECRETS else value


@contextmanager
def connection():
    with _LOCK:
        conn = sqlite3.connect(DB_PATH, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


def jd(obj) -> str:
    return json.dumps(obj or {}, ensure_ascii=False, sort_keys=True, default=str)


def jl(value, default=None):
    if value is None:
        return default if default is not None else {}
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default if default is not None else {}


def init_db() -> None:
    with connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id            TEXT PRIMARY KEY,
                agent_name        TEXT NOT NULL,
                task              TEXT DEFAULT '',
                scenario          TEXT DEFAULT 'custom',
                kind              TEXT DEFAULT 'original',
                status            TEXT DEFAULT 'running',
                parent_run_id     TEXT,
                from_step         INTEGER,
                started_at        TEXT,
                ended_at          TEXT,
                steps             INTEGER DEFAULT 0,
                cost_usd          REAL DEFAULT 0,
                error             TEXT,
                root_cause_step   INTEGER,
                root_cause_summary TEXT,
                root_cause_confidence REAL,
                meta_json         TEXT DEFAULT '{}'
            );

            CREATE TABLE IF NOT EXISTS events (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id       TEXT NOT NULL REFERENCES runs(run_id) ON DELETE CASCADE,
                step_id      INTEGER NOT NULL,
                parent_step  INTEGER,
                ts           TEXT NOT NULL,
                tool         TEXT NOT NULL,
                event_type   TEXT DEFAULT 'tool_call',
                input_json   TEXT DEFAULT '{}',
                output_json  TEXT DEFAULT '{}',
                status       TEXT DEFAULT 'success',
                error        TEXT,
                duration_ms  INTEGER DEFAULT 0,
                cost_usd     REAL DEFAULT 0,
                cost_source  TEXT DEFAULT 'estimated',
                side_effect  INTEGER DEFAULT 0,
                checkpoint   INTEGER DEFAULT 0,
                lineage_json TEXT DEFAULT '[]',
                note         TEXT DEFAULT '',
                UNIQUE(run_id, step_id)
            );

            CREATE TABLE IF NOT EXISTS trace_values (
                run_id      TEXT NOT NULL,
                step_id     INTEGER NOT NULL,
                key         TEXT NOT NULL,
                value_json  TEXT NOT NULL,
                source_step INTEGER,
                PRIMARY KEY (run_id, step_id, key)
            );

            CREATE TABLE IF NOT EXISTS findings (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id        TEXT NOT NULL REFERENCES runs(run_id) ON DELETE CASCADE,
                kind          TEXT NOT NULL,
                severity      TEXT DEFAULT 'warning',
                step_id       INTEGER,
                title         TEXT NOT NULL,
                detail        TEXT DEFAULT '',
                evidence_json TEXT DEFAULT '[]',
                confidence    REAL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_events_run ON events(run_id, step_id);
            CREATE INDEX IF NOT EXISTS idx_findings_run ON findings(run_id);
            CREATE INDEX IF NOT EXISTS idx_runs_status ON runs(status);
            """
        )
        # Lightweight migration for databases created before cost_source existed.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(events)")}
        if "cost_source" not in columns:
            conn.execute(
                "ALTER TABLE events ADD COLUMN cost_source TEXT DEFAULT 'estimated'"
            )


# --------------------------------------------------------------------------- #
# runs
# --------------------------------------------------------------------------- #
def create_run(run_id, agent_name, task="", scenario="custom", kind="original",
               parent_run_id=None, from_step=None, started_at=None, meta=None):
    with connection() as conn:
        conn.execute(
            """INSERT INTO runs
               (run_id, agent_name, task, scenario, kind, status, parent_run_id,
                from_step, started_at, meta_json)
               VALUES (?,?,?,?,?,'running',?,?,?,?)""",
            (run_id, agent_name, task, scenario, kind, parent_run_id, from_step,
             started_at, jd(meta or {})),
        )
    return get_run(run_id)


def get_run(run_id):
    with connection() as conn:
        row = conn.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
    return dict(row) if row else None


def list_runs(limit=50):
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM runs ORDER BY started_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def update_run(run_id, **fields):
    if not fields:
        return
    allowed = {"status", "ended_at", "steps", "cost_usd", "error", "root_cause_step",
               "root_cause_summary", "root_cause_confidence", "meta_json", "task"}
    cols = [k for k in fields if k in allowed]
    if not cols:
        return
    with connection() as conn:
        conn.execute(
            f"UPDATE runs SET {', '.join(k + '=?' for k in cols)} WHERE run_id=?",
            [fields[k] for k in cols] + [run_id],
        )


def next_run_id():
    with connection() as conn:
        row = conn.execute(
            "SELECT MAX(CAST(SUBSTR(run_id, 5) AS INTEGER)) AS n FROM runs "
            "WHERE run_id GLOB 'run_[0-9]*'"
        ).fetchone()
    n = (row["n"] or 4700) + 1
    return f"run_{n}"


# --------------------------------------------------------------------------- #
# events / values / findings
# --------------------------------------------------------------------------- #
def insert_event(run_id, step_id, tool, input_obj, output_obj, status="success",
                 error=None, duration_ms=0, cost_usd=0.0, cost_source="estimated",
                 side_effect=False, checkpoint=False, parent_step=None,
                 event_type="tool_call", lineage=None, note="", ts=None):
    from datetime import datetime, timezone

    with connection() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO events
               (run_id, step_id, parent_step, ts, tool, event_type, input_json,
                output_json, status, error, duration_ms, cost_usd, cost_source,
                side_effect, checkpoint, lineage_json, note)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (run_id, step_id, parent_step, ts or datetime.now(timezone.utc).isoformat(),
             tool, event_type, jd(safe(input_obj)), jd(safe(output_obj)), status, error,
             duration_ms, cost_usd, cost_source or "estimated",
             int(bool(side_effect)), int(bool(checkpoint)),
             jd(lineage or []), note),
        )
        if isinstance(output_obj, dict):
            for key, value in output_obj.items():
                conn.execute(
                    "INSERT OR REPLACE INTO trace_values (run_id, step_id, key, value_json, source_step) "
                    "VALUES (?,?,?,?,?)",
                    (run_id, step_id, key, jd(safe(value)), step_id),
                )


def list_events(run_id):
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM events WHERE run_id=? ORDER BY step_id", (run_id,)
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["input"] = jl(d.pop("input_json"))
        d["output"] = jl(d.pop("output_json"))
        d["lineage"] = jl(d.pop("lineage_json"), [])
        d["side_effect"] = bool(d["side_effect"])
        d["checkpoint"] = bool(d["checkpoint"])
        out.append(d)
    return out


def get_values(run_id):
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM trace_values WHERE run_id=? ORDER BY step_id", (run_id,)
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["value"] = jl(d.pop("value_json"))
        out.append(d)
    return out


def insert_finding(run_id, kind, severity, step_id, title, detail,
                   evidence=None, confidence=0.0):
    with connection() as conn:
        conn.execute(
            """INSERT INTO findings
               (run_id, kind, severity, step_id, title, detail, evidence_json, confidence)
               VALUES (?,?,?,?,?,?,?,?)""",
            (run_id, kind, severity, step_id, title, detail, jd(evidence or []), confidence),
        )


def clear_findings(run_id):
    with connection() as conn:
        conn.execute("DELETE FROM findings WHERE run_id=?", (run_id,))


def list_findings(run_id):
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM findings WHERE run_id=? ORDER BY id", (run_id,)
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["evidence"] = jl(d.pop("evidence_json"), [])
        out.append(d)
    return out


def delete_run(run_id):
    with connection() as conn:
        conn.execute("DELETE FROM findings WHERE run_id=?", (run_id,))
        conn.execute("DELETE FROM trace_values WHERE run_id=?", (run_id,))
        conn.execute("DELETE FROM events WHERE run_id=?", (run_id,))
        conn.execute("DELETE FROM runs WHERE run_id=?", (run_id,))


def clear_all():
    with connection() as conn:
        conn.execute("DELETE FROM findings")
        conn.execute("DELETE FROM trace_values")
        conn.execute("DELETE FROM events")
        conn.execute("DELETE FROM runs")
