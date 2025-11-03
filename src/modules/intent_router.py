"""
intent_router.py

Simple rule-based intent parser and router for the hybrid voice assistant.

Responsibilities:
- parse_intent(text) -> { intent: str, entities: dict }
  - Rule-based extraction for: play_music, add_event, list_events, weather, stop, open_app
- route_intent(intent_dict, context) -> { status, message, data }
  - Calls into provided context objects (music_player, calendar, tts) when available.
  - Context keys expected:
      - music_player: object with play/pause/resume/stop/list_songs/current_song()
      - calendar: object/module with add_event, list_events, delete_event
      - tts: object with speak(text) and stop()

Notes:
- Parser is intentionally simple and modular so it can be swapped out later.
"""

from typing import Dict, Any, Optional
import re
from datetime import datetime, timedelta

# --- Parsing utilities ---


def _find_quoted(text: str) -> Optional[str]:
    m = re.search(r'["\'](.+?)["\']', text)
    if m:
        return m.group(1).strip()
    return None


def _extract_after_keyword(text: str, keyword: str) -> Optional[str]:
    # return the remainder of text after the first occurrence of keyword
    idx = text.find(keyword)
    if idx == -1:
        return None
    tail = text[idx + len(keyword):].strip()
    # stop at common separators
    tail = re.split(r'\b(on|at|for|in|please|to|,|\.)\b', tail)[0].strip()
    return tail or None


def _extract_date_word(text: str) -> Optional[str]:
    text = text.lower()
    if "today" in text:
        return datetime.utcnow().date().isoformat()
    if "tomorrow" in text:
        return (datetime.utcnow().date() + timedelta(days=1)).isoformat()
    # simple ISO date search YYYY-MM-DD
    m = re.search(r'(\d{4}-\d{2}-\d{2})', text)
    if m:
        return m.group(1)
    return None


def _extract_time(text: str) -> Optional[str]:
    m = re.search(r'(\d{1,2}:\d{2})(?:\s*(am|pm))?', text, flags=re.I)
    if m:
        t = m.group(1)
        ampm = m.group(2)
        if ampm:
            return f"{t} {ampm.lower()}"
        return t
    # simple hour like "at 7pm"
    m2 = re.search(r'\b(at|around)?\s*(\d{1,2})(?:\s*(am|pm))\b', text, flags=re.I)
    if m2:
        return f"{m2.group(2)} {m2.group(3).lower()}"
    return None


# --- Public parser ---


def parse_intent(text: str) -> Dict[str, Any]:
    """
    Parse free-form text into a simple intent dict.

    Returns:
      {
        "intent": "<intent_name>",
        "entities": { ... }
      }

    Supported intents: play_music, add_event, list_events, weather, stop, open_app
    """
    if not text:
        return {"intent": "unknown", "entities": {}}

    raw = text.strip()
    lower = raw.lower()

    # play music / play song
    if any(k in lower for k in ["play", "listen to", "start playing"]):
        # try quoted song first
        song = _find_quoted(raw)
        if not song:
            # try patterns like "play {song}" or "listen to {song}"
            for kw in ["play", "listen to", "start playing", "play the song", "play song"]:
                candidate = _extract_after_keyword(lower, kw)
                if candidate:
                    song = candidate
                    break
        entities = {}
        if song:
            entities["song_name"] = song
        return {"intent": "play_music", "entities": entities}

    # add event / schedule / create event
    if any(k in lower for k in ["add event", "create event", "schedule", "set a meeting", "book"]):
        title = _find_quoted(raw) or _extract_after_keyword(lower, "add event") or _extract_after_keyword(lower, "create event") \
            or _extract_after_keyword(lower, "schedule") or _extract_after_keyword(lower, "set a meeting") or None
        date = _extract_date_word(lower)
        time = _extract_time(lower)
        entities = {}
        if title:
            entities["event_title"] = title
        if date:
            entities["date"] = date
        if time:
            entities["time"] = time
        return {"intent": "add_event", "entities": entities}

    # list events / what's on / show my events
    if any(k in lower for k in ["list events", "what's on", "what is on", "show events", "my schedule", "agenda"]):
        date = _extract_date_word(lower)
        entities = {}
        if date:
            entities["date"] = date
        return {"intent": "list_events", "entities": entities}

    # weather
    if "weather" in lower:
        city = None
        # look for "in CITY"
        m = re.search(r'weather(?: in| for)? ([A-Za-z\s]+)', raw, flags=re.I)
        if m:
            city = m.group(1).strip()
        entities = {}
        if city:
            entities["city"] = city
        return {"intent": "weather", "entities": entities}

    # stop
    if any(k in lower for k in ["stop", "halt", "pause music", "stop music", "stop playing"]):
        return {"intent": "stop", "entities": {}}

    # open app
    if any(k in lower for k in ["open", "launch", "start app", "open app"]):
        app = None
        # try "open X"
        m = re.search(r'open (?:the )?([A-Za-z0-9_\- ]+)', raw, flags=re.I)
        if m:
            app = m.group(1).strip()
        entities = {}
        if app:
            entities["app_name"] = app
        return {"intent": "open_app", "entities": entities}

    # fallback
    return {"intent": "unknown", "entities": {}}


# --- Router ---


def route_intent(intent_dict: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Route parsed intent to the corresponding action.

    Parameters:
      - intent_dict: output from parse_intent()
      - context: optional dict supplying objects/modules:
          - music_player, calendar, tts

    Returns:
      { "status": "ok"|"error", "message": str, "data": Any }
    """
    context = context or {}
    intent = intent_dict.get("intent", "unknown")
    entities = intent_dict.get("entities", {})

    try:
        if intent == "play_music":
            music = context.get("music_player")
            song = entities.get("song_name")
            if music is None:
                # try importing a real player if available; otherwise report not available
                try:
                    from modules.music_player import MusicPlayer  # type: ignore
                    # No music_dir given, can't auto-init
                    return {"status": "error", "message": "Music player not initialized in context", "data": None}
                except Exception:
                    return {"status": "error", "message": "Music player not available", "data": None}
            # if no song specified, play first
            try:
                if not song:
                    songs = music.list_songs()
                    if not songs:
                        return {"status": "error", "message": "No songs available", "data": None}
                    music.play(0)
                    return {"status": "ok", "message": f"Playing {songs[0]}", "data": {"song": songs[0]}}
                else:
                    music.play(song)
                    return {"status": "ok", "message": f"Playing {song}", "data": {"song": song}}
            except Exception as e:
                return {"status": "error", "message": f"Failed to play song: {e}", "data": None}

        if intent == "add_event":
            calendar = context.get("calendar")
            title = entities.get("event_title") or "Untitled"
            date = entities.get("date")
            time = entities.get("time")
            if calendar is None:
                try:
                    from modules import calendar_local as calendar_local  # type: ignore
                    calendar = calendar_local
                except Exception:
                    return {"status": "error", "message": "Local calendar not available", "data": None}
            # Build start ISO string; naive combination if both date and time present
            start = date or datetime.utcnow().date().isoformat()
            if time:
                # try to combine into ISO datetime (no timezone)
                try:
                    start = f"{start}T{time if ':' in time else time + ':00'}"
                except Exception:
                    pass
            try:
                ev = calendar.add_event(title=title, start=start, description="")
                return {"status": "ok", "message": "Event added", "data": ev}
            except Exception as e:
                return {"status": "error", "message": f"Failed to add event: {e}", "data": None}

        if intent == "list_events":
            calendar = context.get("calendar")
            if calendar is None:
                try:
                    from modules import calendar_local as calendar_local  # type: ignore
                    calendar = calendar_local
                except Exception:
                    return {"status": "error", "message": "Local calendar not available", "data": None}
            date = entities.get("date")
            try:
                events = calendar.list_events(date=date) if date else calendar.list_events()
                return {"status": "ok", "message": f"Found {len(events)} events", "data": events}
            except Exception as e:
                return {"status": "error", "message": f"Failed to list events: {e}", "data": None}

        if intent == "weather":
            city = entities.get("city") or "current location"
            # This router does not implement weather fetching; return structured response to allow caller
            return {"status": "ok", "message": f"Would fetch weather for {city}", "data": {"city": city}}

        if intent == "stop":
            # try to stop music and tts if present
            mp = context.get("music_player")
            tts = context.get("tts")
            stopped = []
            try:
                if mp:
                    mp.stop()
                    stopped.append("music")
            except Exception:
                pass
            try:
                if tts:
                    tts.stop()
                    stopped.append("tts")
            except Exception:
                pass
            if stopped:
                return {"status": "ok", "message": f"Stopped: {', '.join(stopped)}", "data": None}
            return {"status": "ok", "message": "Nothing to stop", "data": None}

        if intent == "open_app":
            app = entities.get("app_name", "application")
            # No app-launching implemented here; return action suggestion
            return {"status": "ok", "message": f"Would open {app}", "data": {"app": app}}

        return {"status": "error", "message": "Unknown intent", "data": None}
    except Exception as e:
        return {"status": "error", "message": f"Routing error: {e}", "data": None}


if __name__ == "__main__":
    """
    Quick manual demo:
      python3 src/modules/intent_router.py

    Shows parse_intent on sample phrases.
    """
    samples = [
        "Play the song 'Yesterday' by The Beatles",
        "Add event Dinner with Alice on 2025-11-10 at 19:00",
        "What's on today?",
        "What's the weather in Paris?",
        "Stop the music",
        "Open Spotify"
    ]
    for s in samples:
        parsed = parse_intent(s)
        print("Input:", s)
        print("Parsed:", parsed)
        print("---")