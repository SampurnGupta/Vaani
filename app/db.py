"""SQLite connection helper, schema initialization, and tiny repositories."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from app.config import load_settings

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_path(db_path: str | None = None) -> Path:
    """Resolve the SQLite database path and ensure its parent directory exists."""
    resolved = Path(db_path or load_settings().database_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def connect(db_path: str | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with row factory and foreign keys enabled."""
    conn = sqlite3.connect(str(get_db_path(db_path)), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager that commits on success and rolls back on exception."""
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | None = None) -> None:
    """Create tables from schema.sql if they do not exist."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with db_session(db_path) as conn:
        conn.executescript(schema_sql)


def get_patient_by_phone(conn: sqlite3.Connection, phone: str) -> dict[str, Any] | None:
    """Fetch a patient row by normalized +91 phone number."""
    row = conn.execute(
        "SELECT id, phone, name, preferred_language, consent_at, created_at "
        "FROM patients WHERE phone = ?",
        (phone,),
    ).fetchone()
    return dict(row) if row is not None else None


def get_visits_for_patient(conn: sqlite3.Connection, patient_id: int) -> list[dict[str, Any]]:
    """Return visits for a patient ordered newest-first."""
    rows = conn.execute(
        "SELECT id, patient_id, started_at, ended_at, transcript_json, "
        "structured_json, approved_at, report_token, report_language "
        "FROM visits WHERE patient_id = ? ORDER BY started_at DESC, id DESC",
        (patient_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def is_db_empty(conn: sqlite3.Connection) -> bool:
    """Return True if no clinic has been seeded yet."""
    row = conn.execute("SELECT COUNT(*) AS c FROM clinics").fetchone()
    return row is None or int(row["c"]) == 0
