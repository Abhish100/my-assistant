"""Simple music playback using python-vlc (falls back to print)."""
from typing import Optional

try:
    import vlc
    VLC_AVAILABLE = True
except Exception:
    VLC_AVAILABLE = False


class MusicPlayer:
    def __init__(self):
        self.player = None
        if VLC_AVAILABLE:
            self.player = vlc.MediaPlayer()

    def play_file(self, path: str) -> None:
        if self.player:
            media = vlc.Media(path)
            self.player.set_media(media)
            self.player.play()
            print(f"Playing {path} (via VLC)")
        else:
            print(f"Play (fallback): {path}")

    def stop(self) -> None:
        if self.player:
            self.player.stop()
        else:
            print("Stop (fallback)")
