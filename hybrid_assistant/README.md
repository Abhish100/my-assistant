# Hybrid Assistant (MVP)

Built a hybrid offline–online voice assistant using Python with support for:

- Offline speech recognition via **VOSK** (local model)
- Offline text-to-speech via **pyttsx3**
- Online integrations: **OpenWeather** for weather queries (OpenAI optional)
- Music playback (local files via `python-vlc`), local JSON-based calendar
- Modular architecture: STT, TTS, intent router, plugins

Quick start

1. Copy `.env.example` -> `.env` and set `OPENWEATHER_API_KEY` (optional)
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python -m hybrid_assistant.cli`

Notes

- VOSK requires a model (download separately) and setting `VOSK_MODEL_PATH` in `.env`.
- The CLI supports a text-mode fallback for environments without microphone access.

## Usage

- Run the CLI (text mode): `python -m hybrid_assistant.cli` and choose `(t)` for text input.
- For voice mode you must set `VOSK_MODEL_PATH` and have audio devices available.

## Tests

- Run unit tests: `pytest hybrid_assistant/tests` (tests mock network calls where possible).
