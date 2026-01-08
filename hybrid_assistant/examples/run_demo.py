"""Simple demo that runs a few intents programmatically (no audio required)."""
from hybrid_assistant.tts import TTS
from hybrid_assistant.intent_router import IntentRouter


def run():
    tts = TTS()
    router = IntentRouter(weather_api_key=None)

    commands = [
        "say Hello, this is a demo",
        "play sample.mp3",
        "weather in Berlin",
        "add event Demo Meeting on 2026-01-20",
        "list events",
    ]

    for cmd in commands:
        print("Input:", cmd)
        intent = router.parse(cmd)
        out = router.handle(intent)
        print("Output:", out)
        tts.speak(out)


if __name__ == "__main__":
    run()
