from hybrid_assistant.tts import TTS


def test_tts_speak():
    t = TTS()
    # should not raise
    t.speak("Hello world")
    assert True
