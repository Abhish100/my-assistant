from hybrid_assistant.intent_router import IntentRouter


def test_parse_weather():
    r = IntentRouter()
    assert r.parse("weather in Paris")["intent"] == "weather"
    assert r.parse("weather in Paris")["city"] == "Paris"


def test_parse_play():
    r = IntentRouter()
    assert r.parse("play song.mp3")["intent"] == "play"
    assert r.parse("play song.mp3")["target"] == "song.mp3"


def test_add_and_list_events(tmp_path):
    cal_file = tmp_path / "cal.json"
    r = IntentRouter()
    r.calendar = r.calendar.__class__(path=str(cal_file))
    intent = r.parse("add event Team Meeting on 2026-01-10")
    assert intent["intent"] == "add_event"
    out = r.handle(intent)
    assert "Event" in out
    li = r.handle({"intent": "list_events"})
    assert "2026-01-10" in li
