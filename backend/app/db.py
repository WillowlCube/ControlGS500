"""Database utilities for the GS500 maintenance tracker.

This module encapsulates all interactions with the SQLite database used by
the GS500 app. It creates the required tables on first run and exposes
simple helper functions for executing queries and returning results in
dictionary form. Using a lightweight wrapper around the standard library
`sqlite3` module keeps the backend free of any external dependencies,
ensuring it can run in environments without network access.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


DB_PATH = Path(__file__).resolve().parent.parent / "data.db"


def _dict_factory(cursor: sqlite3.Cursor, row: Tuple[Any, ...]) -> Dict[str, Any]:
    """Convert SQLite rows to dictionaries keyed by column name."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


def init_db() -> None:
    """Ensure the database and required tables exist.

    If the file does not exist, it will be created. Tables are created
    using `CREATE TABLE IF NOT EXISTS` statements so calling this function
    multiple times is safe.
    """
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS bikes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                alias TEXT,
                year INTEGER,
                odometer INTEGER DEFAULT 0,
                photo_url TEXT,
                created_at TEXT NOT NULL,
                owner_id TEXT
            );

            CREATE TABLE IF NOT EXISTS maintenance_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bike_id INTEGER NOT NULL REFERENCES bikes(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                type TEXT CHECK(type IN ('T','I','R')) NOT NULL,
                interval_km INTEGER,
                interval_months INTEGER,
                system TEXT,
                active INTEGER NOT NULL DEFAULT 1,
                note TEXT
            );

            CREATE TABLE IF NOT EXISTS service_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bike_id INTEGER NOT NULL REFERENCES bikes(id) ON DELETE CASCADE,
                date TEXT NOT NULL,
                km INTEGER NOT NULL,
                cost REAL,
                workshop TEXT,
                note TEXT
            );

            CREATE TABLE IF NOT EXISTS service_event_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL REFERENCES service_events(id) ON DELETE CASCADE,
                item_id INTEGER NOT NULL REFERENCES maintenance_items(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS odometer_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bike_id INTEGER NOT NULL REFERENCES bikes(id) ON DELETE CASCADE,
                date TEXT NOT NULL,
                km INTEGER NOT NULL
            );
            """
        )
        conn.commit()


@contextmanager
def get_db(readonly: bool = False) -> Iterable[sqlite3.Connection]:
    """Context manager that yields a SQLite connection.

    If `readonly` is True the database is opened in read-only mode. The
    connection will return rows as dictionaries.
    """
    if readonly:
        uri = f"file:{DB_PATH}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
    else:
        conn = sqlite3.connect(DB_PATH)
    conn.row_factory = _dict_factory
    try:
        yield conn
    finally:
        conn.close()


def execute(query: str, params: Tuple[Any, ...] = ()) -> int:
    """Execute a write query and return the last row id."""
    with get_db() as conn:
        cur = conn.execute(query, params)
        conn.commit()
        return cur.lastrowid


def fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
    """Execute a read query and return all rows as a list of dicts."""
    with get_db(readonly=True) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def fetch_one(query: str, params: Tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
    """Execute a read query and return a single row as a dict or None."""
    with get_db(readonly=True) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()
