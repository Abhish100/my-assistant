"""
Unit tests for intent_router (rule-based parsing + routing).

Run with:
    pytest -q
"""

import sys
import os
import pytest
from unittest.mock import MagicMock

# Ensure src/ is on sys.path so we can import modules.* (dev container layout)
TEST_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_PATH = os.path.join(TEST_ROOT, "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

from modules import intent_router  # type: ignore


def test_parse_play_music_simple():
    inp = "Play the song Yesterday by the Beatles"
    out = intent_router.parse_intent(inp)
    assert out["intent"] == "play_music"
    # song_name may be present and include "yesterday" lowercased or original quoted text
    assert "song_name" in out["entities"] or out["entities"] == {}


def test_parse_add_event_with_date_and_time():
    inp = "Add event Dinner with Alice on 2025-11-10 at 19:00"
    out = intent_router.parse_intent(inp)
    assert out["intent"] == "add_event"
    # date and time extraction
    assert out["entities"].get("date") == "2025-11-10"
    assert out["entities"].get("time") is not None

def test_parse_list_events_today():
    inp = "What's on today?"
    out = intent_router.parse_intent(inp)
    assert out["intent"] == "list_events"
    assert "date" in out["entities"]

def test_parse_weather_city():
    inp = "What's the weather in New York?"
    out = intent_router.parse_intent(inp)
    assert out["intent"] == "weather"
    assert out["entities"].get("city") is not None

def test_route_play_uses_music_player():
    # prepare parsed intent
    parsed = {"intent": "play_music", "entities": {"song_name": "Test Song"}}
    # create a mock music player
    mp = MagicMock()
    mp.list_songs.return_value = ["Test Song", "Other.mp3"]
    # ensure play accepts the song
    mp.play = MagicMock()
    ctx = {"music_player": mp}
    res = intent_router.route_intent(parsed, context=ctx)
    assert res["status"] == "ok"
    assert "Playing" in res["message"] or "Playing" in res.get("message", "")
    mp.play.assert_called()

def test_route_add_event_calls_calendar():
    parsed = {"intent": "add_event", "entities": {"event_title": "Meeting", "date": "2025-11-11", "time": "10:00"}}
    cal = MagicMock()
    cal.add_event.return_value = {"id": "123", "title": "Meeting"}
    ctx = {"calendar": cal}
    res = intent_router.route_intent(parsed, context=ctx)
    assert res["status"] == "ok"
    cal.add_event.assert_called()
    assert res["data"]["id"] == "123"

def test_route_list_events_calls_calendar():
    parsed = {"intent": "list_events", "entities": {"date": "2025-11-11"}}
    cal = MagicMock()
    cal.list_events.return_value = [{"id": "1", "title": "A"}]
    ctx = {"calendar": cal}
    res = intent_router.route_intent(parsed, context=ctx)
    assert res["status"] == "ok"
    assert isinstance(res["data"], list)
    cal.list_events.assert_called_with(date="2025-11-11")

def test_route_stop_calls_stop_on_components():
    parsed = {"intent": "stop", "entities": {}}
    mp = MagicMock()
    tts = MagicMock()
    ctx = {"music_player": mp, "tts": tts}
    res = intent_router.route_intent(parsed, context=ctx)
    assert res["status"] == "ok"
    mp.stop.assert_called()
    tts.stop.assert_called()