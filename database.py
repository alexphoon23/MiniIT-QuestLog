import sqlite3

def get_config(key):
        conn = sqlite3.connect("database1.db")
        try:
                row = conn.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
                return row[0] if row else None
        except sqlite3.OperationalError:
                return None
        finally:
                conn.close()