import os
import requests
from database1 import get_config

RAWG_BASE_URL = "https://api.rawg.io/api/games"


def get_rawg_api_key():
    """Prefer a key saved in system_config, falling back to environment variable."""
    db_key = get_config("rawg_api_key")
    if db_key and db_key.strip():
        return db_key.strip()
    return os.environ.get("RAWG_API_KEY", "").strip()


def extract_genres(game_obj):
    """Turn RAWG's genres list into a clean comma-separated string."""
    genres = game_obj.get("genres") or []
    return ", ".join(g.get("name", "") for g in genres if g.get("name"))


def search_rawg_games(query="", genre=""):
    """Search RAWG and return normalized game dicts ready for templates or SQLite."""
    api_key = get_rawg_api_key()
    if not api_key:
        raise ValueError("RAWG API key is not configured.")

    params = {"key": api_key, "page_size": 12}
    if query.strip():
        params["search"] = query.strip()
    if genre.strip():
        params["genres"] = genre.strip().lower()

    resp = requests.get(RAWG_BASE_URL, params=params, timeout=10)
    resp.raise_for_status()
    raw_results = resp.json().get("results", [])

    games = []
    for item in raw_results:
        games.append({
            "rawg_id": item.get("id"),
            "title": item.get("name", "Unknown Title"),
            "genre": extract_genres(item),
            "release_date": item.get("released") or "",
            "cover_url": item.get("background_image") or "",
        })
    return games