"""OpenWeather integration helpers."""
from typing import Optional
import os
import requests

OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"


def get_weather(city: str, api_key: Optional[str] = None) -> str:
    api_key = api_key or os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENWEATHER_API_KEY not set")

    params = {"q": city, "units": "metric", "appid": api_key}
    resp = requests.get(OPENWEATHER_URL, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    weather = data.get("weather", [{}])[0].get("description", "")
    temp = data.get("main", {}).get("temp")
    city_name = data.get("name", city)
    return f"Weather in {city_name}: {weather}, {temp}°C"
