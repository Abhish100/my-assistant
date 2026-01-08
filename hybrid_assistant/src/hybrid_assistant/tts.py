"""Simple TTS wrapper using pyttsx3 with graceful fallback."""
from typing import Optional

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except Exception:
    PYTTSX3_AVAILABLE = False


class TTS:
    def __init__(self, voice: Optional[str] = None, rate: int = 150):
        self.engine = None
        if PYTTSX3_AVAILABLE:
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", rate)
            if voice:
                self.engine.setProperty("voice", voice)

    def speak(self, text: str) -> None:
        if self.engine:
            self.engine.say(text)
            self.engine.runAndWait()
        else:
            print("TTS (fallback):", text)
