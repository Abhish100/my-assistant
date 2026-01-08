"""Very small intent router using keyword matching for MVP."""
from typing import Optional
from .weather import get_weather
from .music_player import MusicPlayer
from .calendar_local import LocalCalendar


class IntentRouter:
    def __init__(self, weather_api_key: Optional[str] = None):
        self.weather_api_key = weather_api_key
        self.music = MusicPlayer()
        self.calendar = LocalCalendar()

    def parse(self, text: str) -> dict:
        text = text.lower().strip()
        if text.startswith("weather") or "weather" in text:
            # support "weather in Paris"
            parts = text.split()
            if "in" in parts:
                city = parts[parts.index("in") + 1]
            else:
                city = "".join(parts[1:]) if len(parts) > 1 else ""
            return {"intent": "weather", "city": city}
        if text.startswith("play") or text.startswith("start"):
            parts = text.split(maxsplit=1)
            target = parts[1] if len(parts) > 1 else ""
            return {"intent": "play", "target": target}
        if text.startswith("add event") or text.startswith("create event"):
            # naive: "add event TEAM_MEETING on 2026-01-10"
            parts = text.split(" on ")
            title = parts[0].replace("add event", "").strip()
            date = parts[1].strip() if len(parts) > 1 else ""
            return {"intent": "add_event", "title": title, "date": date}
        if text.startswith("list events") or text.startswith("what's my schedule"):
            return {"intent": "list_events"}
        if text.startswith("say"):
            return {"intent": "say", "text": text.replace("say", "", 1).strip()}
        return {"intent": "unknown", "text": text}

    def handle(self, intent: dict) -> str:
        name = intent.get("intent")
        if name == "weather":
            city = intent.get("city") or ""
            if not city:
                return "Please specify a city for weather queries."
            try:
                return get_weather(city, api_key=self.weather_api_key)
            except Exception as e:
                return f"Error fetching weather: {e}"
        if name == "play":
            target = intent.get("target") or ""
            if not target:
                return "Please specify what to play (file path)."
            self.music.play_file(target)
            return f"Playing {target}"
        if name == "add_event":
            title = intent.get("title") or "Untitled"
            date = intent.get("date") or ""
            self.calendar.add_event(title=title, date=date)
            return f"Event '{title}' added on {date}"
        if name == "list_events":
            events = self.calendar.list_events()
            if not events:
                return "No events found."
            lines = [f"- {e['date']}: {e['title']}" for e in events]
            return "Events:\n" + "\n".join(lines)
        if name == "say":
            return intent.get("text", "")
        return "Sorry, I didn't understand that."
