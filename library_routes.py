import sqlite3

from flask import Blueprint, jsonify, request, session

from rawg_client import get_rawg_game_details

library = Blueprint("library", __name__)

DB_PATH = "database1.db"

try:
    from importlib import import_module

    _database1 = import_module("database1")
    _project_get_db = getattr(_database1, "get_db", None)
except ImportError:
    _project_get_db = None


def get_connection():
    if _project_get_db is not None:
        return _project_get_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_library_table():
    """Create the user_games table if it does not exist. Call once at startup."""
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_games (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            rawg_id      INTEGER NOT NULL,
            title        TEXT NOT NULL,
            genre        TEXT DEFAULT '',
            release_date TEXT DEFAULT '',
            cover_url    TEXT DEFAULT '',
            status       TEXT DEFAULT 'Plan to Play',
            UNIQUE (user_id, rawg_id)
        )
        """
    )
    conn.commit()


def current_user_id():
    return session.get("user_id", 1)

#Routes for the library API endpoints.
@library.route("/library", methods=["GET"])
def list_games():
    """Return the current user's library (handy for testing add/remove)."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT rawg_id, title, genre, release_date, cover_url, status "
        "FROM user_games WHERE user_id = ? ORDER BY title",
        (current_user_id(),),
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@library.route("/library/add", methods=["POST"])
def add_game():
    """Add a game by RAWG id. Body: {"rawg_id": 3498}"""
    data = request.get_json(silent=True) or {}
    rawg_id = data.get("rawg_id")

    try:
        rawg_id = int(rawg_id)
    except (TypeError, ValueError):
        return jsonify(error="rawg_id is required and must be a number"), 400

    try:
        game = get_rawg_game_details(rawg_id)
    except ValueError as exc:  
        return jsonify(error=str(exc)), 500
    except Exception:
        return jsonify(error="Could not fetch game from RAWG"), 502

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO user_games "
            "(user_id, rawg_id, title, genre, release_date, cover_url) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                current_user_id(),
                rawg_id,
                game["title"],
                game["genre"],
                game["release_date"],
                game["cover_url"],
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify(error="Game is already in your library"), 409

    return jsonify(ok=True, game=game), 201


@library.route("/library/remove/<int:rawg_id>", methods=["DELETE"])
def remove_game(rawg_id):
    """Remove a game from the current user's library."""
    conn = get_connection()
    cur = conn.execute(
        "DELETE FROM user_games WHERE user_id = ? AND rawg_id = ?",
        (current_user_id(), rawg_id),
    )
    conn.commit()

    if cur.rowcount == 0:
        return jsonify(error="Game not found in your library"), 404
<<<<<<< Updated upstream
    return jsonify(ok=True)
=======
    return jsonify(ok=True)

VALID_STATUSES = ["Playing", "Completed", "Plan to Play", "Dropped"]

@library.route("/library/status/<int:rawg_id>", methods=["PUT"])
def update_status(rawg_id):
    """Change a game's tracking status. Body: {"status": "Playing"}"""
    data = request.get_json(silent=True) or {}
    status = data.get("status")

    if status not in VALID_STATUSES:
        return jsonify(error=f"status must be one of {VALID_STATUSES}"), 400

    conn = get_connection()
    cur = conn.execute(
        "UPDATE user_games SET status = ? WHERE user_id = ? AND rawg_id = ?",
        (status, current_user_id(), rawg_id),
    )
    conn.commit()

    if cur.rowcount ==0:
        return jsonify(error="Game not found in your library"), 404
    return jsonify(ok=True, status=status)
>>>>>>> Stashed changes
