from hybrid_assistant.calendar_local import LocalCalendar


def test_local_calendar(tmp_path):
    file = tmp_path / "cal.json"
    cal = LocalCalendar(path=str(file))
    cal.add_event("Test", "2026-01-01", "Details")
    events = cal.list_events()
    assert len(events) == 1
    assert events[0]["title"] == "Test"
