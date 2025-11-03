"""
Minimal Flask web GUI for the hybrid voice assistant.

Routes:
- GET  /         -> status page (online/offline, currently playing, upcoming events)
- POST /speak    -> form/json {"text": "..."} -> speak text via offline TTS
- POST /command  -> form/json {"command": "..."} -> parse & route intent, returns JSON result

Run:
  pip install Flask
  export FLASK_APP=src/web_app.py
  flask run --host=0.0.0.0

Then open:
  $BROWSER http://127.0.0.1:5000
"""
from pathlib import Path
import sys
import json
import logging

# Ensure src/ is on path so we can import modules package
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Lazy import Flask to keep module import safe if Flask is missing
try:
    from flask import Flask, request, jsonify
except Exception:
    Flask = None  # type: ignore

# Import assistant modules (best-effort)
try:
    from modules import voice_input, tts as tts_module, music_player, calendar_local, online_helpers, intent_router  # type: ignore
except Exception:
    # If imports fail, we'll still run but endpoints will return informative errors
    voice_input = None  # type: ignore
    tts_module = None  # type: ignore
    music_player = None  # type: ignore
    calendar_local = None  # type: ignore
    online_helpers = None  # type: ignore
    intent_router = None  # type: ignore

app = None
if Flask is None:
    # Provide a clear runtime error if Flask missing
    raise RuntimeError("Flask is required to run the web GUI. Install with: pip install Flask")
else:
    app = Flask(__name__)
    logging.getLogger("werkzeug").setLevel(logging.INFO)


# Initialize components (best-effort)
RESOURCES_DIR = SRC_DIR / "resources"
MUSIC_DIR = RESOURCES_DIR / "music"
tts_instance = None
music_instance = None
try:
    if tts_module is not None:
        try:
            tts_instance = tts_module.TTSOffline()
        except Exception:
            tts_instance = None
    if music_player is not None:
        try:
            music_instance = music_player.MusicPlayer(str(MUSIC_DIR))
        except Exception:
            music_instance = None
except Exception:
    pass


# Simple HTML templates
_STATUS_HTML = """
<!doctype html>
<html>
<head><title>Hybrid Voice Assistant</title>
<style>
body {{ font-family: sans-serif; max-width: 900px; margin: 32px; }}
.section {{ margin-bottom: 20px; }}
button {{ padding: 8px 12px; }}
</style>
</head>
<body>
  <h1>Hybrid Voice Assistant — Status</h1>
  <div class="section">
    <strong>Online:</strong> {online}<br>
    <strong>Currently playing:</strong> {playing}
  </div>

  <div class="section">
    <h3>Upcoming events (next 7 days)</h3>
    <pre>{events}</pre>
  </div>

  <div class="section">
    <h3>Speak text</h3>
    <form method="post" action="/speak">
      <input name="text" style="width:70%" placeholder="Text to speak" />
      <button type="submit">Speak</button>
    </form>
  </div>

  <div class="section">
    <h3>Send command</h3>
    <form method="post" action="/command">
      <input name="command" style="width:70%" placeholder="Command (e.g. Play 'Yesterday')" />
      <button type="submit">Send</button>
    </form>
  </div>

  <footer style="margin-top:24px;color:#666">Run logs available in src/resources/assistant.log</footer>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def status_page():
    # Connectivity
    online = "unknown"
    try:
        online = "online" if (online_helpers and online_helpers.is_connected()) else "offline"
    except Exception:
        online = "offline"

    # Currently playing
    playing = "none"
    try:
        if music_instance:
            cur = music_instance.current_song()
            if cur:
                playing = f"{cur.get('name')} (index {cur.get('index')})"
    except Exception:
        playing = "unknown"

    # Upcoming events (list next 7 days)
    events_text = "unavailable"
    try:
        if calendar_local:
            evs = calendar_local.list_events()
            events_text = json.dumps(evs[:20], indent=2)
    except Exception:
        events_text = "error retrieving events"

    return _STATUS_HTML.format(online=online, playing=playing, events=events_text)


@app.route("/speak", methods=["POST"])
def route_speak():
    data = request.get_json(silent=True) or request.form
    text = data.get("text") if isinstance(data, dict) else None
    if not text:
        return jsonify({"status": "error", "message": "No text provided"}), 400
    if not tts_instance:
        return jsonify({"status": "error", "message": "TTS not available on server"}), 500
    try:
        tts_instance.speak(text)
        return jsonify({"status": "ok", "message": "Speaking", "text": text})
    except Exception as e:
        return jsonify({"status": "error", "message": f"TTS error: {e}"}), 500


@app.route("/command", methods=["POST"])
def route_command():
    data = request.get_json(silent=True) or request.form
    cmd = data.get("command") if isinstance(data, dict) else None
    if not cmd:
        return jsonify({"status": "error", "message": "No command provided"}), 400
    if intent_router is None:
        return jsonify({"status": "error", "message": "Intent router not available"}), 500
    try:
        parsed = intent_router.parse_intent(cmd)
        response = intent_router.route_intent(parsed, context={"music_player": music_instance, "calendar": calendar_local, "tts": tts_instance})
        return jsonify({"status": "ok", "parsed": parsed, "response": response})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Command processing failed: {e}"}), 500


if __name__ == "__main__":
    # Allow running directly for quick testing
    print("Starting Flask web GUI on http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)