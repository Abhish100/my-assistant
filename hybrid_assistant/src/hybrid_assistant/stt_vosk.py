"""Simple VOSK-based STT wrapper with text fallback for tests."""
from typing import Optional

try:
    from vosk import Model, KaldiRecognizer
    import sounddevice as sd
    import json
    VOSK_AVAILABLE = True
except Exception:
    VOSK_AVAILABLE = False


class STT:
    def __init__(self, model_path: Optional[str] = None, sample_rate: int = 16000):
        self.model_path = model_path
        self.sample_rate = sample_rate
        self.model = None
        if VOSK_AVAILABLE and model_path:
            self.model = Model(model_path)

    def recognize_from_text(self, text: str) -> str:
        """Test helper: return provided text as recognized speech."""
        return text

    def recognize_from_microphone(self, timeout: int = 10) -> str:
        """Record from the default microphone and return recognized text.

        Falls back to raising if VOSK is not available or no model is loaded.
        """
        if not VOSK_AVAILABLE or not self.model:
            raise RuntimeError("VOSK not available or model not provided; use text mode for testing")

        rec = KaldiRecognizer(self.model, self.sample_rate)

        def callback(indata, frames, time, status):
            if status:
                print("STT status:", status)
            if rec.AcceptWaveform(indata.tobytes()):
                pass

        print("Recording (press Ctrl+C to stop)...")
        try:
            with sd.RawInputStream(samplerate=self.sample_rate, blocksize=8000, dtype="int16", channels=1, callback=callback):
                sd.sleep(timeout * 1000)
        except KeyboardInterrupt:
            pass

        res = rec.FinalResult()
        try:
            parsed = json.loads(res)
            return parsed.get("text", "")
        except Exception:
            return ""
