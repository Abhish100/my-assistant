"""
tts.py

Text-to-speech helpers.

Responsibilities:
- TTSOffline: non-blocking offline TTS using pyttsx3 with adjustable voice and rate.
- tts_google: optional online fallback using gTTS that saves an MP3 file and returns its path.
- TODO: add voice selection UI, platform-specific audio backend options, and unit tests.
"""

from typing import Optional
import threading
import queue
import os
import tempfile

# Lazy imports so module can be imported even if packages are missing
try:
    import pyttsx3
except Exception:
    pyttsx3 = None

try:
    from gtts import gTTS
except Exception:
    gTTS = None

DEFAULT_RATE = 150
DEFAULT_VOICE = None  # select default system voice when None


class TTSOffline:
    """
    Non-blocking offline TTS using pyttsx3.

    Usage:
        tts = TTSOffline(rate=140)
        tts.speak("Hello world")
        # speak is non-blocking; call tts.stop() to stop playback and worker thread.
    """

    def __init__(self, voice: Optional[str] = DEFAULT_VOICE, rate: int = DEFAULT_RATE):
        if pyttsx3 is None:
            raise RuntimeError("pyttsx3 is required for TTSOffline. Install with `pip install pyttsx3`.")
        self._engine = pyttsx3.init()
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue()
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Configure engine
        try:
            if voice is not None:
                # Attempt to set voice by id (may vary by platform)
                voices = self._engine.getProperty("voices")
                # Try to find a matching voice id or name; fallback to first
                chosen = None
                for v in voices:
                    if voice in (v.id, getattr(v, "name", "")):
                        chosen = v.id
                        break
                if chosen:
                    self._engine.setProperty("voice", chosen)
            self._engine.setProperty("rate", rate)
        except Exception:
            # Ignore configuration errors; engine may still work with defaults
            pass

        # Start worker thread
        self._worker = threading.Thread(target=self._worker_loop, name="TTSOfflineWorker", daemon=True)
        self._worker.start()

    def _worker_loop(self):
        while not self._stop_event.is_set():
            try:
                item = self._queue.get(timeout=0.3)
            except queue.Empty:
                continue
            if item is None:
                # sentinel to exit
                break
            text = item
            try:
                # pyttsx3 is synchronous for runAndWait; run in this dedicated thread
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception:
                # swallow errors to keep worker alive
                pass
            finally:
                self._queue.task_done()

    def speak(self, text: str) -> None:
        """
        Queue text for non-blocking speech.

        Parameters
        ----------
        text : str
            Text to be spoken. Returns immediately.
        """
        if self._stop_event.is_set():
            # If stopped, ignore new requests
            return
        # Enqueue text for the worker to consume
        try:
            self._queue.put_nowait(text)
        except Exception:
            # In unlikely event of queue failure, ignore
            pass

    def stop(self) -> None:
        """
        Stop current playback and terminate worker thread.

        This attempts to stop current utterance and cleanly exit the worker.
        """
        with self._lock:
            # Ask engine to stop current utterance
            try:
                self._engine.stop()
            except Exception:
                pass
            # Signal worker to exit
            self._stop_event.set()
            # Put sentinel to wake worker if blocked
            try:
                self._queue.put_nowait(None)
            except Exception:
                pass
            # Join worker thread briefly
            if self._worker and self._worker.is_alive():
                self._worker.join(timeout=1.0)


def tts_google(text: str, filename: Optional[str] = None) -> str:
    """
    Create an MP3 of text using gTTS (Google Text-to-Speech) and return the filepath.

    Parameters
    ----------
    text : str
        Text to synthesize.
    filename : Optional[str]
        Output path. If not provided an automatically named temp file is used.

    Returns
    -------
    str
        Path to the saved MP3 file.

    Raises
    ------
    RuntimeError if gTTS is not available.
    """
    if gTTS is None:
        raise RuntimeError("gTTS is required for tts_google. Install with `pip install gTTS`.")
    if not filename:
        fd, path = tempfile.mkstemp(prefix="tts_", suffix=".mp3")
        os.close(fd)
        filename = path
    try:
        tts = gTTS(text)
        tts.save(filename)
        return filename
    except Exception as e:
        # On failure, attempt to remove partial file
        try:
            if filename and os.path.exists(filename):
                os.remove(filename)
        except Exception:
            pass
        raise RuntimeError(f"gTTS synthesis failed: {e}") from e


if __name__ == "__main__":
    """
    Small examples:

    - Offline:
        python3 /workspaces/Vexa/src/modules/tts.py

    - The example below speaks "Hello" non-blocking and then stops after 3 seconds.
    """
    import time

    # Example: offline TTS (pyttsx3)
    try:
        t = TTSOffline(rate=140)
        t.speak("Hello from the offline T T S module.")
        print("Spoken (non-blocking). Waiting 3s before stopping.")
        time.sleep(3)
        t.stop()
        print("Stopped.")
    except RuntimeError as re:
        print("Offline TTS not available:", re)

    # Example: gTTS (online) -> save to temp file
    try:
        mp3 = tts_google("This is a gTTS example.", None)
        print("Saved gTTS MP3 to:", mp3)
    except RuntimeError as re:
        print("gTTS not available:", re)

"""
Minimal TTS using pyttsx3 if available, otherwise prints.
"""
import threading
try:
    import pyttsx3
except Exception:
    pyttsx3 = None

class TTSOffline:
    def __init__(self, voice=None, rate=150):
        if pyttsx3:
            self.engine = pyttsx3.init()
            try:
                self.engine.setProperty("rate", rate)
            except Exception:
                pass
        else:
            self.engine = None

    def _speak_block(self, text):
        if self.engine:
            self.engine.say(text)
            self.engine.runAndWait()
        else:
            print("[TTS]", text)

    def speak(self, text: str, wait: bool=False):
        t = threading.Thread(target=self._speak_block, args=(text,), daemon=True)
        t.start()
        if wait:
            t.join()

    def stop(self):
        if self.engine:
            try:
                self.engine.stop()
            except Exception:
                pass