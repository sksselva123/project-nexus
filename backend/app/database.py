"""SQLite database layer (stdlib sqlite3 only)."""
import os
import sqlite3
from pathlib import Path

_BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
_DEFAULT_DB = _BASE_DIR / "nexus.db"

_memory_conn = None


def _resolve_db_path():
    # Test / override env vars take precedence.
    for var in ("NEXUS_DB_PATH", "DATABASE_URL"):
        val = os.environ.get(var)
        if val:
            val = val.strip()
            if val.startswith("sqlite:///"):
                val = val[len("sqlite:///"):]
            elif val.startswith("sqlite://"):
                val = val[len("sqlite://"):]
            return val
    return str(_DEFAULT_DB)


def get_db_path():
    return _resolve_db_path()


def get_connection():
    global _memory_conn
    path = _resolve_db_path()
    if path == ":memory:":
        if _memory_conn is None:
            _memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            _memory_conn.row_factory = sqlite3.Row
        return _memory_conn
    # Ensure parent dir exists
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def row_to_dict(row):
    if row is None:
        return None
    return dict(row)


def rows_to_dicts(rows):
    return [dict(r) for r in rows]


def init_db():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id),
            goal TEXT NOT NULL,
            type TEXT,
            status TEXT DEFAULT 'pending',
            progress INTEGER DEFAULT 0,
            approval_required INTEGER DEFAULT 0,
            approval_status TEXT,
            result_summary TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS subtasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER REFERENCES tasks(id),
            title TEXT,
            agent TEXT,
            status TEXT DEFAULT 'pending',
            order_index INTEGER DEFAULT 0,
            depends_on TEXT,
            result TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS agents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            role TEXT,
            description TEXT,
            status TEXT DEFAULT 'idle',
            tasks_completed INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER REFERENCES tasks(id),
            agent TEXT,
            action TEXT,
            status TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS execution_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER REFERENCES tasks(id),
            level TEXT DEFAULT 'info',
            message TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id),
            key TEXT,
            value TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id),
            filename TEXT,
            original_name TEXT,
            size INTEGER,
            content_type TEXT,
            path TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER REFERENCES tasks(id),
            user_id INTEGER REFERENCES users(id),
            title TEXT,
            format TEXT,
            path TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER REFERENCES tasks(id),
            user_id INTEGER REFERENCES users(id),
            reason TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now')),
            decided_at TEXT
        );
        """)
        conn.commit()
    finally:
        if _resolve_db_path() != ":memory:":
            conn.close()
