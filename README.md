# hybrid-voice-assistant

Quickstart
1. Create and activate a Python 3.11+ virtualenv:
   python3 -m venv .venv
   source .venv/bin/activate

2. Install deps:
   pip install -r requirements.txt

3. VOSK model:
   - Download a VOSK model (e.g. small-en-us) from https://alphacephei.com/vosk/models
   - Extract and place at: src/resources/vosk-model
   - Or set MODEL_PATH in src/main.py to your model location.

4. API keys (optional):
   - Create `src/resources/keys.json` (gitignored). Example:
     {
       "OPENWEATHER_KEY": "your_openweather_api_key",
       "OPENAI_API_KEY": "sk-..."
     }
   - Or set environment variables: export OPENWEATHER_KEY=... export OPENAI_API_KEY=...

Run the demo
  python -m src.main

Sample voice commands (one per line)
- Play "Yesterday" -> plays local song matching substring
- Add event "Dinner" on 2025-11-10 at 19:00 -> adds to local calendar
- What's on today? -> lists today's events
- What's the weather in Paris? -> fetches online weather if connected
- Stop -> stops music and TTS
- Open Spotify -> intent to open app (not implemented)

Troubleshooting
- Microphone issues: ensure PulseAudio/ALSA permissions; run `arecord -l` to list devices.
- VOSK model not found: place model under src/resources/vosk-model or update MODEL_PATH in src/main.py.
- python-vlc issues: ensure libvlc is installed on the system (apt install vlc or libvlc-dev).
- OpenAI/OpenWeather: ensure keys are set either in env or keys.json.

Contributing
- Fork, create feature branch, run tests, open PR.
- Follow conventional commits (see .github/PULL_REQUEST_TEMPLATE.md)

License
- MIT (adjust as needed)

---

**New package:** `hybrid_assistant` — a minimal hybrid offline–online voice assistant scaffold lives in the `hybrid_assistant/` directory (VOSK STT, pyttsx3 TTS, OpenWeather integration, file-based calendar, and tests). See `hybrid_assistant/README.md` for setup and usage.