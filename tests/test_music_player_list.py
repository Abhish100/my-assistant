"""
Test listing songs from a music directory. Skip if python-vlc not available.
"""
import os
import tempfile
import pytest

vlc = pytest.importorskip("vlc")
from modules.music_player import MusicPlayer


def test_list_songs(tmp_path):
    # create dummy files
    (tmp_path / "song1.mp3").write_text("fake")
    (tmp_path / "song2.wav").write_text("fake")
    mp = MusicPlayer(str(tmp_path))
    songs = mp.list_songs()
    assert "song1.mp3" in songs
    assert "song2.wav" in songs