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


def _normalize_game(game_data: dict) -> dict:
    return {
        "rawg_id": game_data.get("id"),
        "title": (game_data.get("name") or "Unknown Title").strip(),
        "genre": _format_genres(game_data),
        "release_date": game_data.get("released") or "",
        "cover_url": game_data.get("background_image") or "",
        "rating": game_data.get("rating"),
        "metacritic": game_data.get("metacritic"),
    }


def _request_rawg(url: str, params: dict) -> dict:
    api_key = get_rawg_api_key()
    if not api_key:
        raise ValueError(
            "RAWG API key is not configured. Set RAWG_API_KEY or save rawg_api_key in system_config."
        )
request_params = {**params, "key": api_key}
    try:
        response = SESSION.get(url, params=request_params, timeout=10)
    except requests.Timeout as exc:
        raise RawgApiError("RAWG API request timed out.") from exc

    if response.status_code in (401, 403):
        raise RawgApiError("RAWG API key was rejected. Check or rotate it in /admin/api-key.")
    if response.status_code == 429:
        raise RawgApiError("RAWG API rate limit reached. Please wait and try again.")
    response.raise_for_status()

    try:
        data = response.json()
    except ValueError as exc:
        raise RawgApiError("Received invalid JSON from RAWG API.") from exc

    if not isinstance(data, dict):
        raise RawgApiError("Unexpected response format from RAWG API.")
    
    def search_rawg_games(query: str = "", genre: str = "", page_size: int = 12) -> list[dict]:
     """Search RAWG API and return normalized game dictionaries."""
    
    clean_query = query.strip()
    clean_genre = genre.strip().lower()
    size = max(1, min(40, int(page_size)))

    cache_key = ("search", clean_query.lower(), clean_genre, size)
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    params = {"page_size": size}
    if clean_query:
        params["search"] = clean_query
    if clean_genre:
        params["genres"] = clean_genre
    payload = _request_rawg(RAWG_GAMES_URL, params)
    results = payload.get("results") or []
    normalized = [_normalize_game(item) for item in results if isinstance(item, dict)]
    _cache_set(cache_key, normalized)
    return normalized


def test_rawg_connection() -> tuple[bool, str]:
    """Lightweight health check for an admin 'Test Connection' button."""
    try:
        search_rawg_games(query="portal", page_size=1)
        return True, "Connected to RAWG API successfully."
    except (ValueError, RawgApiError, requests.RequestException) as exc:
        return False, str(exc)


+search_games = search_rawg_games