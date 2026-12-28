import os
import time 
import requests
from database import get_config

RAWG_GAMES_URL = "https://api.rawg.io/api/games"
session = requests.Session()
CACHE: dict[tuple, tuple[float, object]] = {}
CACHE_TTL_SECONDS = 300 


class RawgApiError(RuntimeError):
    """Raised for actionable RAWG API responses (auth, rate limits, bad payloads)."""


def get_rawg_api_key() -> str:
    """Return the RAWG API key from system_config, falling back to RAWG_API_KEY."""
    db_key = get_config("rawg_api_key")
    if db_key and db_key.strip():
        return db_key.strip()
    return os.environ.get("RAWG_API_KEY", "").strip()


def _cache_get(cache_key: tuple):
    entry = CACHE.get(cache_key)
    if not entry:
        return None
    expires_at, value = entry
    if time.monotonic() > expires_at:
        CACHE.pop(cache_key, None)
        return None
    return value


def _cache_set(cache_key: tuple, value) -> None:
    CACHE[cache_key] = (time.monotonic() + CACHE_TTL_SECONDS, value)


def clear_rawg_cache() -> None:
    """Call after updating or clearing the RAWG API key."""
    CACHE.clear()


def _format_genres(game_data):
    """Convert RAWG's genres list into a comma-separated string."""
    genres = game_data.get("genres") or []
    return ", ".join(
        g.get("name", "").strip() for g in genres if isinstance(g, dict) and g.get("name")
    )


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