"""
online_helpers.py

Utilities for determining network connectivity so the assistant can choose
between online and offline modes.

Responsibilities:
- Provide a simple, fast connectivity check (TCP to 1.1.1.1:53).
- Provide lightweight online helpers: get_weather, wiki_summary, web_search_snippet.
- Be robust and return a boolean quickly.
- TODO: add HTTP-based checks, proxy support, retries and logging.
"""

from typing import Union, Optional, Dict, Any, Tuple
import socket
import argparse
import sys
import requests
import time
import threading
import os
import json
import urllib.parse
from pathlib import Path

# Simple in-memory cache (key -> (timestamp, value))
_CACHE: Dict[str, Tuple[float, Any]] = {}
_CACHE_TTL = 60.0  # seconds
_CACHE_LOCK = threading.Lock()

# Default resources path for optional API keys
_RESOURCES_DIR = Path(__file__).resolve().parents[1] / "resources"
_KEYS_PATH = _RESOURCES_DIR / "keys.json"


def is_connected(timeout: Union[int, float] = 3) -> bool:
    """
    Check internet connectivity by opening a TCP socket to 1.1.1.1:53 (Cloudflare DNS).

    Parameters
    ----------
    timeout : int | float
        Socket timeout in seconds (default: 3).

    Returns
    -------
    bool
        True if a connection was established, False otherwise.

    Notes
    -----
    - Uses a literal IP to avoid DNS resolution.
    - This is a quick liveness check and may yield false negatives on networks that
      block outbound DNS or specific IPs/ports.
    """
    host = "1.1.1.1"
    port = 53
    try:
        # create_connection will raise OSError on failure; using context manager to close socket
        with socket.create_connection((host, port), timeout):
            return True
    except OSError:
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Quick connectivity check (connects to 1.1.1.1:53). Exit code 0 = connected."
    )
    parser.add_argument(
        "-t",
        "--timeout",
        type=float,
        default=3.0,
        help="socket timeout in seconds (default: 3.0)",
    )
    args = parser.parse_args()
    ok = is_connected(args.timeout)
    print("Connected" if ok else "Not connected")
    sys.exit(0 if ok else 1)

# Added online helpers (weather, wiki, web search) with simple in-memory caching.


def _cache_get(key: str):
    with _CACHE_LOCK:
        item = _CACHE.get(key)
        if item:
            ts, val = item
            if time.time() - ts <= _CACHE_TTL:
                return val
            else:
                del _CACHE[key]
    return None


def _cache_set(key: str, value: Any):
    with _CACHE_LOCK:
        _CACHE[key] = (time.time(), value)


def _load_key_from_file(env_name: str) -> Optional[str]:
    """
    Try to load API key from environment variable first, then from src/resources/keys.json.
    """
    val = os.environ.get(env_name)
    if val:
        return val
    try:
        if _KEYS_PATH.exists():
            with open(_KEYS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get(env_name)
    except Exception:
        pass
    return None


def get_weather(city: str, api_key_env: str = "OPENWEATHER_KEY", timeout: float = 5.0) -> Dict[str, Any]:
    """
    Fetch current weather for a city using OpenWeatherMap API.

    Parameters
    ----------
    city : str
        City name (e.g. "London,uk" or "Paris").
    api_key_env : str
        Environment variable name or key name in src/resources/keys.json that holds the API key.
    timeout : float
        Request timeout in seconds.

    Returns
    -------
    dict
        Structured dict containing at least: city, temp_c, description, raw (full API response).

    Raises
    ------
    RuntimeError on missing API key or HTTP/API errors.
    """
    if not city:
        raise ValueError("City must be provided for get_weather().")

    cache_key = f"weather:{city.lower()}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    key = _load_key_from_file(api_key_env)
    if not key:
        raise RuntimeError(
            f"OpenWeather API key not found. Set environment var {api_key_env} or put it in {_KEYS_PATH}."
        )

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": key, "units": "metric"}
    try:
        resp = requests.get(url, params=params, timeout=timeout)
    except requests.RequestException as e:
        raise RuntimeError(f"Weather request failed: {e}") from e

    if resp.status_code != 200:
        try:
            err = resp.json()
        except Exception:
            err = resp.text
        raise RuntimeError(f"OpenWeather API error ({resp.status_code}): {err}")

    data = resp.json()
    out = {
        "city": data.get("name") or city,
        "temp_c": data.get("main", {}).get("temp"),
        "description": None,
        "raw": data,
    }
    weather = data.get("weather")
    if isinstance(weather, list) and weather:
        out["description"] = weather[0].get("description")
    _cache_set(cache_key, out)
    return out


def wiki_summary(query: str, sentences: int = 2, timeout: float = 5.0) -> str:
    """
    Return a short Wikipedia summary for a query.

    Uses the 'wikipedia' package if available, otherwise falls back to Wikipedia REST API.

    Returns a plain text summary (may be empty string on not found).

    Raises RuntimeError on network/API errors.
    """
    if not query:
        raise ValueError("Query must be provided for wiki_summary().")

    cache_key = f"wiki:{query.lower()}:{sentences}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    # Try wikipedia package first
    try:
        import wikipedia  # type: ignore
        try:
            summary = wikipedia.summary(query, sentences=sentences)
            _cache_set(cache_key, summary)
            return summary
        except Exception:
            # fall back to REST API if package fails (page not found or disambiguation)
            pass
    except Exception:
        # wikipedia package not available; fall back
        pass

    # REST API fallback: https://en.wikipedia.org/api/rest_v1/page/summary/{title}
    title = urllib.parse.quote(query)
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
    try:
        resp = requests.get(url, timeout=timeout, headers={"Accept": "application/json"})
    except requests.RequestException as e:
        raise RuntimeError(f"Wikipedia request failed: {e}") from e

    if resp.status_code == 200:
        try:
            doc = resp.json()
            extract = doc.get("extract", "")
            # naive truncation to sentences if needed
            if sentences and extract:
                parts = extract.split(". ")
                summary = ". ".join(parts[:sentences]).strip()
                if not summary.endswith("."):
                    summary = summary + (". " if summary else "")
                summary = summary.strip()
            else:
                summary = extract
            _cache_set(cache_key, summary)
            return summary or ""
        except Exception as e:
            raise RuntimeError(f"Failed to parse Wikipedia response: {e}") from e
    elif resp.status_code == 404:
        return ""
    else:
        raise RuntimeError(f"Wikipedia API error ({resp.status_code}): {resp.text}")


def web_search_snippet(query: str, timeout: float = 5.0) -> str:
    """
    Return a short web-search snippet for a query.

    Uses DuckDuckGo Instant Answer API (no API key required). If the API or network
    is unavailable returns a clear error string.

    Returns a short string suitable for speaking.

    Raises RuntimeError on network/API errors.
    """
    if not query:
        raise ValueError("Query must be provided for web_search_snippet().")

    cache_key = f"search:{query.lower()}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    # DuckDuckGo instant answer API
    url = "https://api.duckduckgo.com/"
    params = {"q": query, "format": "json", "no_html": 1, "skip_disambig": 1}
    try:
        resp = requests.get(url, params=params, timeout=timeout, headers={"Accept": "application/json"})
    except requests.RequestException as e:
        raise RuntimeError(f"Search request failed: {e}") from e

    if resp.status_code != 200:
        raise RuntimeError(f"Search API error ({resp.status_code}): {resp.text}")

    try:
        data = resp.json()
    except Exception as e:
        raise RuntimeError(f"Failed to parse search response: {e}") from e

    # Prefer AbstractText, then RelatedTopics
    snippet = data.get("AbstractText")
    if snippet:
        _cache_set(cache_key, snippet)
        return snippet

    related = data.get("RelatedTopics")
    if related and isinstance(related, list):
        # Try to find first meaningful text
        for item in related:
            if isinstance(item, dict):
                txt = item.get("Text") or item.get("Result")
                if txt:
                    _cache_set(cache_key, txt)
                    return txt
            elif isinstance(item, list) and item:
                candidate = item[0]
                if isinstance(candidate, dict) and candidate.get("Text"):
                    _cache_set(cache_key, candidate.get("Text"))
                    return candidate.get("Text")

    # No good snippet found
    return "I can't search right now."

# end of added helpers

# Optional ChatGPT integration (safe, optional)
def chatgpt_query(prompt: str, api_key_env: str = "OPENAI_API_KEY", max_retries: int = 3, timeout: float = 10.0) -> str:
    """
    Query OpenAI Chat Completions (optional).

    - Requires `openai` Python package (`pip install openai`) and an API key set in the environment
      variable OPENAI_API_KEY or in src/resources/keys.json under that key name.
    - Uses a short system prompt: "You are a concise assistant for a voice assistant device. Answer
      in 30 words or less suitable to be read aloud."
    - Handles rate limits with exponential backoff and caches results for 1 minute.

    Raises:
      - RuntimeError if API key is missing, package not installed, or API errors occur.
    """
    if not prompt:
        raise ValueError("Prompt must be provided for chatgpt_query().")

    cache_key = f"chatgpt:{prompt}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    key = _load_key_from_file(api_key_env)
    if not key:
        raise RuntimeError(
            f"OpenAI API key not found. Set environment var {api_key_env} or add it to {_KEYS_PATH}."
        )

    try:
        import openai
    except Exception:
        raise RuntimeError("openai package is required for chatgpt_query(). Install with `pip install openai`.")

    openai.api_key = key
    system_msg = "You are a concise assistant for a voice assistant device. Answer in 30 words or less suitable to be read aloud."

    messages = [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": prompt},
    ]

    last_err = None
    for attempt in range(max_retries):
        try:
            resp = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=150,
                timeout=timeout,
            )
            content = resp["choices"][0]["message"]["content"].strip()
            # enforce 30-word maximum (safety to ensure short spoken responses)
            words = content.split()
            if len(words) > 30:
                content = " ".join(words[:30]).rstrip()
            _cache_set(cache_key, content)
            return content
        except Exception as e:
            last_err = e
            # handle OpenAI rate limits explicitly if available
            err_type = getattr(e, "__class__", None)
            is_rate = False
            try:
                is_rate = isinstance(e, openai.error.RateLimitError)  # type: ignore
            except Exception:
                is_rate = False
            # backoff on rate limits, else re-raise
            if is_rate or getattr(e, "http_status", None) == 429:
                wait = 2 ** attempt
                time.sleep(wait)
                continue
            raise RuntimeError(f"OpenAI API error: {e}") from e

    raise RuntimeError(f"OpenAI API rate limited or unavailable (retries exhausted): {last_err}")