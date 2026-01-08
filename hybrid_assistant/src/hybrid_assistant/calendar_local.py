"""Local file-based calendar for simple event management."""
from typing import List, Dict
import json
from pathlib import Path


class LocalCalendar:
    def __init__(self, path: str = "calendar.json"):
        self.path = Path(path)
        if not self.path.exists():
            self._write([])

    def _read(self) -> List[Dict]:
        return json.loads(self.path.read_text())

    def _write(self, data: List[Dict]):
        self.path.write_text(json.dumps(data, indent=2))

    def add_event(self, title: str, date: str, details: str = "") -> None:
        data = self._read()
        data.append({"title": title, "date": date, "details": details})
        self._write(data)

    def list_events(self) -> List[Dict]:
        return self._read()
