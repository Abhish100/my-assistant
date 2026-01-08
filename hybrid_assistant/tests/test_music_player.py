from hybrid_assistant.music_player import MusicPlayer


def test_music_playback():
    m = MusicPlayer()
    # Should not raise when asking to play a non-existent file (fallback prints)
    m.play_file("nonexistent.mp3")
    m.stop()
    assert True
