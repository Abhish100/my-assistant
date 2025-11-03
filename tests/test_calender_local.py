"""
Tests for calendar_local add/list/delete using tmp_path.
"""
import json
import os
from modules import calendar_local
import pytest


def test_add_list_delete(tmp_path, monkeypatch):
    # Redirect calendar path to tmp file
    calendar_file = tmp_path / "calendar.json"
    monkeypatch.setattr(calendar_local, "_CALENDAR_PATH", calendar_file)

    ev = calendar_local.add_event("Test Meeting", start="2025-11-11T10:00:00", end="2025-11-11T11:00:00", description="x")
    assert "id" in ev
    evs = calendar_local.list_events()
    assert any(e["id"] == ev["id"] for e in evs)
    deleted = calendar_local.delete_event(ev["id"])
    assert deleted is True
    evs2 = calendar_local.list_events()
    assert not any(e["id"] == ev["id"] for e in evs2)