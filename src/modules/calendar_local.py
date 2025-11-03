"""
calendar_local.py

Minimal calendar_local storing events at src/resources/calendar.json
"""

from pathlib import Path
import json
from uuid import uuid4
from datetime import datetime, timezone

_RES = Path(__file__).resolve().parents[1] / "resources"
_RES.mkdir(exist_ok=True)
_CAL = _RES / "calendar.json"

def _load():
    if not _CAL.exists():
        return {"events": []}
    try:
        return json.loads(_CAL.read_text(encoding="utf-8"))
    except Exception:
        return {"events": []}

def _save(data):
    _CAL.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def add_event(title: str, start: str, end: str=None, description: str=""):
    data = _load()
    ev = {"id": str(uuid4()), "title": title, "start": start, "end": end, "description": description, "created_at": datetime.now(timezone.utc).isoformat()}
    data.setdefault("events", []).append(ev)
    _save(data)
    return ev

def list_events(date: str=None):
    data = _load()
    return data.get("events", [])

def delete_event(event_id: str):
    data = _load()
    orig = len(data.get("events", []))
    data["events"] = [e for e in data.get("events", []) if e.get("id") != event_id]
    _save(data)
    return len(data["events"]) != orig