"""Minimal CLI glue: text-mode fallback + optional voice mode."""
import os
from .stt_vosk import STT
from .tts import TTS
from .intent_router import IntentRouter


def main():
    print("Hybrid Assistant (MVP) — text mode. Say 'help' for commands.")
    stt = STT(model_path=os.getenv("VOSK_MODEL_PATH"))
    tts = TTS()
    router = IntentRouter(weather_api_key=os.getenv("OPENWEATHER_API_KEY"))

    while True:
        try:
            mode = input("(t)ext or (v)oice? (q to quit) > ").strip().lower()
            if mode in ("q", "quit"):
                break
            if mode == "v":
                try:
                    text = stt.recognize_from_microphone()
                except Exception as e:
                    print("Voice input not available:", e)
                    continue
            else:
                text = input("You> ")

            if not text:
                continue
            if text.lower().strip() in ("q", "quit", "exit"):
                break
            if text.lower().strip() == "help":
                print("Commands: weather in <city>, play <path>, add event <title> on <YYYY-MM-DD>, list events, say <text>")
                continue

            intent = router.parse(text)
            result = router.handle(intent)
            tts.speak(result)
            print("Assistant>", result)

        except KeyboardInterrupt:
            print("Exiting...")
            break


if __name__ == "__main__":
    main()
