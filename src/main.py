"""
Main controller for hybrid-voice-assistant.

Responsibilities / example usage:
- Instantiates modules: voice_input, tts, music_player, calendar_local, online_helpers, intent_router.
- Main loop:
    1) Check connectivity -> online_mode True/False.
    2) Listen using VOSK (offline). If empty/failed and online_mode True, fallback to Google STT.
    3) Parse intent and route it.
    4) Speak the routed response with offline TTS.
    5) Continue until user says "exit" / "quit" / "goodbye" (or Ctrl-C).

Example commands supported:
- "Play 'Yesterday'"
- "Add event Dinner on 2025-11-10 at 19:00"
- "What's on today?"
- "What's the weather in Paris?"
- "Stop" (stops music/tts)
- "Exit" (shuts down assistant)

Notes:
- Configure vosk model at src/resources/vosk-model (change MODEL_PATH below).
- Logs go to src/resources/assistant.log.
"""

from pathlib import Path
import sys
import os
import logging
import time

# Ensure src/ is on sys.path so "modules" package imports work when running this script
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Local resources
RESOURCES_DIR = SRC_DIR / "resources"
LOG_PATH = RESOURCES_DIR / "assistant.log"
MODEL_PATH = RESOURCES_DIR / "vosk-model"  # update to your model location
MUSIC_DIR = RESOURCES_DIR / "music"

# Import assistant modules
try:
    from modules import voice_input, tts as tts_module, music_player, calendar_local, online_helpers, intent_router  # type: ignore
except Exception:
    # Best-effort: if modules package not importable, import individual modules from relative path
    from modules import voice_input, tts as tts_module, music_player, calendar_local, online_helpers, intent_router  # type: ignore

def setup_logging():
    RESOURCES_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("assistant")
    logger.setLevel(logging.DEBUG)
    # console
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    # file
    fh = logging.FileHandler(LOG_PATH, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(ch)
    logger.addHandler(fh)
    return logger

def safe_init_tts(logger):
    try:
        tts = tts_module.TTSOffline()
        logger.info("Initialized offline TTS.")
        return tts
    except Exception as e:
        logger.warning("Offline TTS not available: %s", e)
        return None

def safe_init_music(logger):
    try:
        mp = music_player.MusicPlayer(str(MUSIC_DIR))
        logger.info("MusicPlayer initialized with dir: %s", MUSIC_DIR)
        return mp
    except Exception as e:
        logger.warning("MusicPlayer not available or no music: %s", e)
        return None

def get_command():
    if listen_vosk and MODEL_PATH.exists():
        try:
            txt = listen_vosk(str(MODEL_PATH), timeout=5)
            if txt:
                return txt
        except Exception:
            pass
    # Fallback to manual input for demo
    return input("Type a command (or 'exit'): ").strip()

def main():
    logger = setup_logging()
    logger.info("Starting hybrid-voice-assistant main loop.")
    tts = safe_init_tts(logger)
    mp = safe_init_music(logger)
    # calendar_local is a module with functions; no init necessary
    cal = calendar_local
    online = False

    try:
        while True:
            try:
                online = online_helpers.is_connected(timeout=2)
            except Exception as e:
                logger.debug("Connectivity check failed: %s", e)
                online = False
            logger.info("Online: %s", online)

            # Listen (offline VOSK preferred)
            recognized = ""
            try:
                # Attempt VOSK if model exists
                if MODEL_PATH and Path(MODEL_PATH).exists():
                    try:
                        recognized = voice_input.listen_vosk(str(MODEL_PATH), timeout=5)
                        logger.info("VOSK heard: %s", recognized)
                    except Exception as e:
                        logger.debug("VOSK listen failed: %s", e)
                        recognized = ""
                else:
                    logger.debug("VOSK model not found at %s, skipping offline STT.", MODEL_PATH)
            except Exception as e:
                logger.exception("Unexpected error during VOSK listen: %s", e)
                recognized = ""

            # Fallback to Google STT if empty and online
            if (not recognized or recognized.strip() == "") and online:
                try:
                    recognized = voice_input.listen_google(timeout=5)
                    logger.info("Google STT heard: %s", recognized)
                except Exception as e:
                    logger.debug("Google STT failed: %s", e)
                    recognized = ""

            # If still empty, prompt again
            if not recognized:
                logger.info("No speech recognized. Listening again...")
                time.sleep(0.5)
                continue

            text = recognized.strip()
            lower = text.lower()

            # termination phrases
            if any(k in lower for k in ["exit", "quit", "goodbye"]):
                msg = "Goodbye."
                logger.info("Exit command received. Shutting down.")
                if tts:
                    try:
                        tts.speak(msg)
                    except Exception:
                        pass
                break

            # Parse and route intent
            intent = intent_router.parse_intent(text)
            logger.info("Parsed intent: %s", intent)
            response = intent_router.route_intent(intent, context={"music_player": mp, "calendar": cal, "tts": tts})
            status = response.get("status", "error")
            message = response.get("message") or (response.get("data") and str(response.get("data"))) or "Done"
            logger.info("Action result: %s - %s", status, message)

            # Speak result (if TTS available)
            if tts:
                try:
                    tts.speak(message)
                except Exception as e:
                    logger.debug("TTS speak failed: %s", e)
            else:
                # fallback: print to console
                print("Assistant:", message)

            # short pause before next loop
            time.sleep(0.3)

    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received. Shutting down.")
    except Exception as e:
        logger.exception("Unhandled exception in main loop: %s", e)
    finally:
        # Graceful shutdown
        logger.info("Cleaning up resources...")
        try:
            if mp:
                mp.stop()
        except Exception:
            pass
        try:
            if tts:
                tts.stop()
        except Exception:
            pass
        logger.info("Shutdown complete.")

if __name__ == "__main__":
    main()