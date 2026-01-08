import pytest
from hybrid_assistant.weather import get_weather


class DummyResponse:
    def __init__(self, json_data):
        self._json = json_data

    def json(self):
        return self._json

    def raise_for_status(self):
        return None


def test_get_weather(monkeypatch):
    def fake_get(url, params, timeout):
        return DummyResponse({
            "weather": [{"description": "clear sky"}],
            "main": {"temp": 12},
            "name": params.get("q", "")
        })

    monkeypatch.setattr("requests.get", fake_get)
    assert "clear sky" in get_weather("Berlin", api_key="dummy")
