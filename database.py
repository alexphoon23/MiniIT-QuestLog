import sqlite3

DB_PATH = "database1.db"

def get_config(key):
        conn = sqlite3.connect("database1.db")
        try:
                row = conn.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
                return row[0] if row else None
        except sqlite3.OperationalError:
                return None
        finally:
                conn.close()

def set_config(key, value):
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        conn.execute("""
            INSERT INTO config (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (key, value))
        conn.commit()
    finally:
        conn.close()