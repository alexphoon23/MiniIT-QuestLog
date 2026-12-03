"""Reusable SQLite helpers: connections, transactions, queries, migrations, backup, health check."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = "database1.db"



def get_connection(db_path=DB_PATH):
    """Open a connection with sane defaults (dict-like rows, FK enforcement, WAL)."""
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")   
    conn.execute("PRAGMA journal_mode = WAL")  
    return conn


@contextmanager
def db_session(db_path=DB_PATH):
    """Commit on success, roll back on error, always close.

        with db_session() as conn:
            conn.execute("INSERT INTO users (name, role) VALUES (?, ?)", ("Alex", "Admin"))
    """
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()



def fetch_all(sql, params=(), db_path=DB_PATH):
    with db_session(db_path) as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def fetch_one(sql, params=(), db_path=DB_PATH):
    with db_session(db_path) as conn:
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None


def execute(sql, params=(), db_path=DB_PATH):
    """Run INSERT/UPDATE/DELETE. Returns the last inserted row id."""
    with db_session(db_path) as conn:
        return conn.execute(sql, params).lastrowid


def execute_many(sql, rows, db_path=DB_PATH):
    with db_session(db_path) as conn:
        return conn.executemany(sql, rows).rowcount



MIGRATIONS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT,
        role TEXT
    );
    CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        level TEXT NOT NULL,
        source TEXT NOT NULL,
        message TEXT NOT NULL
    );
    """,
    """
    DELETE FROM users WHERE id NOT IN (SELECT MIN(id) FROM users GROUP BY name);
    CREATE UNIQUE INDEX IF NOT EXISTS idx_users_name ON users(name);
    """,
]


def migrate(db_path=DB_PATH):
    """Apply any pending migrations. Safe to call on every app start."""
    conn = get_connection(db_path)
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        for i, script in enumerate(MIGRATIONS[version:], start=version + 1):
            conn.executescript(script)
            conn.execute(f"PRAGMA user_version = {i}")  
            conn.commit()
        return len(MIGRATIONS)
    finally:
        conn.close()



def backup(db_path=DB_PATH, backup_dir="backups"):
    """Consistent online backup (safe even while the DB is in use)."""
    Path(backup_dir).mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = Path(backup_dir) / f"{Path(db_path).stem}_{stamp}.db"
    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(dest)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return str(dest)


def health_check(db_path=DB_PATH):
    """Report integrity, FK violations, and row counts per table."""
    with db_session(db_path) as conn:
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        return {
            "integrity": conn.execute("PRAGMA integrity_check").fetchone()[0],
            "foreign_key_violations": len(conn.execute("PRAGMA foreign_key_check").fetchall()),
            "schema_version": conn.execute("PRAGMA user_version").fetchone()[0],
            "row_counts": {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables},
        }


def log_event(level, source, message, db_path=DB_PATH):
    """Write to the existing `logs` table."""
    return execute(
        "INSERT INTO logs (created_at, level, source, message) VALUES (?, ?, ?, ?)",
        (datetime.now(timezone.utc).isoformat(), level.upper(), source, message),
        db_path,
    )


if __name__ == "__main__":
    migrate()
    print("Database ready:", health_check())
