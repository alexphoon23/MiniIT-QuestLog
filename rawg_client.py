import os
<<<<<<< Updated upstream
import requests
from database import get_config
=======
from importlib import import_module

import requests
>>>>>>> Stashed changes

RAWG_GAMES_URL = "https://api.rawg.io/api/games"


def get_rawg_api_key() -> str:
    """Return the RAWG API key from system_config, falling back to RAWG_API_KEY."""
<<<<<<< Updated upstream
    db_key = get_config("rawg_api_key")
=======
    db_module = import_module("database1.db")
    db_key = db_module.get_config("rawg_api_key")
>>>>>>> Stashed changes
    if db_key and db_key.strip():
        return db_key.strip()
    return os.environ.get("RAWG_API_KEY", "").strip()


def _format_genres(game_data: dict) -> str:
    """Convert RAWG's genres list into a comma-separated string."""
    genres = game_data.get("genres") or []
    names = [g.get("name", "").strip() for g in genres if g.get("name")]
    return ", ".join(names)


def _normalize_game(game_data: dict) -> dict:
    """Map a RAWG game object to the fields used by QuestLog."""
    return {
        "rawg_id": game_data.get("id"),
        "title": game_data.get("name") or "Unknown Title",
        "genre": _format_genres(game_data),
        "release_date": game_data.get("released") or "",
        "cover_url": game_data.get("background_image") or "",
    }


def search_rawg_games(query: str = "", genre: str = "", page_size: int = 12) -> list[dict]:
    """Search RAWG games by title query and/or genre slug."""
    api_key = get_rawg_api_key()
    if not api_key:
        raise ValueError(
            "RAWG API key is not configured. Set RAWG_API_KEY or save rawg_api_key in system_config."
        )

    params = {
        "key": api_key,
        "page_size": max(1, min(40, int(page_size))),
    }

    clean_query = query.strip()
    clean_genre = genre.strip().lower()

    if clean_query:
        params["search"] = clean_query
    if clean_genre:
        params["genres"] = clean_genre

    response = requests.get(RAWG_GAMES_URL, params=params, timeout=10)
    response.raise_for_status()

    payload = response.json()
    results = payload.get("results") or []
    return [_normalize_game(item) for item in results]


def get_rawg_game_details(rawg_id: int) -> dict:
    """Fetch normalized details for a single RAWG game by ID."""
    api_key = get_rawg_api_key()
    if not api_key:
        raise ValueError(
            "RAWG API key is not configured. Set RAWG_API_KEY or save rawg_api_key in system_config."
        )

    response = requests.get(
        f"{RAWG_GAMES_URL}/{int(rawg_id)}",
        params={"key": api_key},
        timeout=10,
    )
    response.raise_for_status()
    return _normalize_game(response.json())