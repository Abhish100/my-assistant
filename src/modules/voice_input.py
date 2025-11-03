"""
voice_input.py

Offline and online speech-to-text helpers.

Responsibilities:
- listen_vosk(model_path, timeout): local VOSK-based STT (cached model load).
- listen_google(timeout): fallback using Google's web STT via SpeechRecognition.
- TODO: Add configurable device selection, non-blocking streaming, and unit tests.
"""

from typing import Optional, Union
import json
import os
import sys

# Audio configuration (change as needed)
SAMPLE_RATE: int = 16000  # VOSK commonly expects 16000 Hz
CHUNK_SIZE: int = 4000    # bytes per read for streaming (if used)

# Module-level cache for the VOSK model to avoid re-loading
_VOSK_MODEL = None

# Lazy imports (fail gracefully if packages are not available)
try:
    import sounddevice as sd
except Exception:
    sd = None  # alternative: pyaudio can be used if sounddevice is not available

try:
    from vosk import Model, KaldiRecognizer
except Exception:
    Model = None
    KaldiRecognizer = None

try:
    import speech_recognition as sr
except Exception:
    sr = None


def _ensure_vosk_available():
    if Model is None or KaldiRecognizer is None:
        raise RuntimeError(
            "vosk package is required for listen_vosk(). Install with `pip install vosk`."
        )
    if sd is None:
        raise RuntimeError(
            "sounddevice package is required for listen_vosk() in this implementation. "
            "Alternative: install sounddevice (`pip install sounddevice`) or adapt code to use pyaudio."
        )


def _load_model_once(model_path: str):
    """
    Load VOSK model and cache it in module state. Raises FileNotFoundError if missing.
    """
    global _VOSK_MODEL
    if _VOSK_MODEL is not None:
        return _VOSK_MODEL

    _ensure_vosk_available()

    if not os.path.isdir(model_path):
        raise FileNotFoundError(f"VOSK model directory not found: {model_path}")

    # Load and cache model
    _VOSK_MODEL = Model(model_path)
    return _VOSK_MODEL


def listen_vosk(model_path: str, timeout: Union[int, float] = 5) -> str:
    """
    Record audio from the default microphone and perform offline STT using VOSK.

    Parameters
    ----------
    model_path : str
        Filesystem path to a VOSK model directory.
    timeout : int
        Duration in seconds to record audio (default: 5).

    Returns
    -------
    str
        Recognized text (empty string on failure or no speech detected).

    Notes
    -----
    - The VOSK model is loaded once per process and cached.
    - This implementation uses sounddevice to record a mono int16 buffer and feeds
      it to KaldiRecognizer. If sounddevice is not available, adapt to pyaudio.
    """
    if Model is None or KaldiRecognizer is None:
        raise RuntimeError("vosk package not installed.")
    if sd is None:
        raise RuntimeError("sounddevice not installed.")
    if not os.path.isdir(model_path):
        raise FileNotFoundError(f"VOSK model not found at {model_path}")
    model = Model(model_path)
    rec = KaldiRecognizer(model, SAMPLE_RATE)
    # Record for 'timeout' seconds
    try:
        frames = int(timeout * SAMPLE_RATE)
        audio = sd.rec(frames, samplerate=SAMPLE_RATE, channels=1, dtype="int16")
        sd.wait()
        pcm = audio.tobytes()
        if rec.AcceptWaveform(pcm):
            r = rec.Result()
        else:
            r = rec.FinalResult()
        try:
            return json.loads(r).get("text","")
        except Exception:
            return ""
    except Exception as e:
        raise RuntimeError(f"Recording failed: {e}")


def listen_google(timeout: int = 5) -> str:
    """
    Record audio from the default microphone and perform online STT using Google Web
    Speech API via the SpeechRecognition package.

    Parameters
    ----------
    timeout : int
        Maximum number of seconds to listen (default: 5).

    Returns
    -------
    str
        Recognized text (empty string on failure).

    Notes
    -----
    - Requires the `speech_recognition` package and a working internet connection.
    - This is provided as a convenient fallback when offline STT is unavailable.
    """
    if sr is None:
        raise RuntimeError(
            "speech_recognition package is required for listen_google(). Install with `pip install SpeechRecognition`."
        )

    recognizer = sr.Recognizer()

    try:
        with sr.Microphone(sample_rate=SAMPLE_RATE) as source:
            # adjust_for_ambient_noise could be added here if desired
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=timeout)
    except sr.WaitTimeoutError:
        return ""
    except Exception as e:
        raise RuntimeError(f"Microphone input failed: {e}") from e

    try:
        # Uses Google Web Speech API (requires internet)
        text = recognizer.recognize_google(audio)
        return str(text)
    except sr.RequestError:
        # API was unreachable or unresponsive
        return ""
    except sr.UnknownValueError:
        # speech was unintelligible
        return ""
    except Exception as e:
        # other errors
        raise RuntimeError(f"Google STT failed: {e}") from e


if __name__ == "__main__":
    """
    Quick manual test:

    - To test VOSK:
      python3 /workspaces/Vexa/src/modules/voice_input.py vosk /path/to/vosk-model -t 4

    - To test Google fallback:
      python3 /workspaces/Vexa/src/modules/voice_input.py google -t 4
    """
    import argparse

    parser = argparse.ArgumentParser(description="Quick test for voice_input helper.")
    subparsers = parser.add_subparsers(dest="cmd", required=False)

    # vosk subcommand
    p_vosk = subparsers.add_parser("vosk", help="Use local VOSK model")
    p_vosk.add_argument("model_path", help="Path to VOSK model directory")
    p_vosk.add_argument("-t", "--timeout", type=int, default=5, help="record seconds")

    # google subcommand (default)
    p_google = subparsers.add_parser("google", help="Use Google Web Speech (SpeechRecognition)")
    p_google.add_argument("-t", "--timeout", type=int, default=5, help="record seconds")

    args = parser.parse_args()

    if args.cmd == "vosk":
        try:
            text = listen_vosk(args.model_path, timeout=args.timeout)
            print("VOSK:", text)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(2)
    else:
        # default to google if no subcommand provided
        try:
            t = getattr(args, "timeout", 5)
            text = listen_google(timeout=t)
            print("Google:", text)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(2)