"""
Unit tests for basic intent parsing (intent_router.parse_intent).
"""
from modules import intent_router


@pytest.mark.parametrize(
    "text,expected_intent",
    [
        ("Play Yesterday by the Beatles", "play_music"),
        ("Add event Dinner on 2025-11-10 at 19:00", "add_event"),
        ("What's on today?", "list_events"),
        ("What's the weather in Paris?", "weather"),
        ("Stop the music", "stop"),
        ("Open Spotify", "open_app"),
        ("", "unknown"),
    ],
)
def test_parse_examples(text, expected_intent):
    p = intent_router.parse_intent(text)
    assert p["intent"] == expected_intent