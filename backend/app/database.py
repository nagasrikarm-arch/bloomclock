"""Small SQLite store; dates are stored as ISO calendar-date strings (YYYY-MM-DD)."""
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(os.getenv("BLOOMCLOCK_DB_PATH", Path(__file__).resolve().parents[1] / "bloomclock.db"))


def initialize_database() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            csrf_token TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            persistent INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS auth_rate_limits (
            ip_hash TEXT PRIMARY KEY,
            window_started TEXT NOT NULL,
            attempts INTEGER NOT NULL
        );
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            flower TEXT NOT NULL, cultivar TEXT NOT NULL DEFAULT '',
            supplier TEXT NOT NULL DEFAULT '', initial_bloom_stage TEXT NOT NULL DEFAULT '',
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK(is_synthetic IN (0,1)),
            is_historical INTEGER NOT NULL DEFAULT 0 CHECK(is_historical IN (0,1)),
            seed_key TEXT,
            received_date TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity > 0),
            current_stage TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seed_key TEXT,
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK(is_synthetic IN (0,1)),
            batch_id INTEGER NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
            observed_on TEXT NOT NULL, bloom_stage TEXT NOT NULL, notes TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seed_key TEXT,
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK(is_synthetic IN (0,1)),
            name TEXT NOT NULL, flower_name TEXT NOT NULL DEFAULT '', event_date TEXT NOT NULL,
            desired_stage TEXT NOT NULL, stem_count INTEGER NOT NULL CHECK(stem_count > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS outcomes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seed_key TEXT,
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK(is_synthetic IN (0,1)),
            event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            batch_id INTEGER REFERENCES batches(id) ON DELETE SET NULL,
            recorded_on TEXT NOT NULL, actual_stage TEXT NOT NULL,
            stems_used INTEGER NOT NULL CHECK(stems_used >= 0), notes TEXT NOT NULL DEFAULT ''
        );
        """)
        # Add fields to databases created by earlier BloomClock versions.
        _ensure_column(db, "sessions", "persistent", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(db, "batches", "supplier", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(db, "batches", "initial_bloom_stage", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(db, "batches", "is_synthetic", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(db, "batches", "is_historical", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(db, "batches", "seed_key", "TEXT")
        _ensure_column(db, "batches", "owner_id", "INTEGER REFERENCES users(id)")
        _ensure_column(db, "observations", "seed_key", "TEXT")
        _ensure_column(db, "observations", "is_synthetic", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(db, "observations", "owner_id", "INTEGER REFERENCES users(id)")
        _ensure_column(db, "events", "flower_name", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(db, "events", "seed_key", "TEXT")
        _ensure_column(db, "events", "is_synthetic", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(db, "events", "owner_id", "INTEGER REFERENCES users(id)")
        _ensure_column(db, "outcomes", "seed_key", "TEXT")
        _ensure_column(db, "outcomes", "is_synthetic", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(db, "outcomes", "owner_id", "INTEGER REFERENCES users(id)")
        db.execute("UPDATE batches SET initial_bloom_stage=current_stage WHERE initial_bloom_stage=''")
        db.executescript("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_batches_seed_key ON batches(seed_key);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_observations_seed_key ON observations(seed_key);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_events_seed_key ON events(seed_key);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_outcomes_seed_key ON outcomes(seed_key);
        CREATE TABLE IF NOT EXISTS seed_memory_records (
            seed_key TEXT PRIMARY KEY,
            retained_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_batches_owner_received ON batches(owner_id, received_date);
        CREATE INDEX IF NOT EXISTS idx_events_owner_date ON events(owner_id, event_date);
        CREATE INDEX IF NOT EXISTS idx_observations_owner_batch ON observations(owner_id, batch_id);
        CREATE INDEX IF NOT EXISTS idx_outcomes_owner_event ON outcomes(owner_id, event_id);
        """)


def _ensure_column(db: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    """Add a missing schema field without discarding existing local records."""
    columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


@contextmanager
def connect():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
