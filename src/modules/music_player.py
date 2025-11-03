"""
music_player.py

Minimal MusicPlayer using python-vlc if available; otherwise simulation.

Responsibilities:
- MusicPlayer: list songs, play by index or name substring, pause/resume/stop playback.
- Gracefully handle missing files and missing python-vlc dependency.
- TODO: support playlists, volume control, events/callbacks, cross-platform audio backend.
"""

import os
import threading
import time
from typing import List, Optional, Union

try:
    import vlc
except Exception:
    vlc = None  # will raise at runtime if used without installation

AUDIO_EXTS = (".mp3", ".wav", ".flac", ".ogg", ".m4a")


class MusicPlayer:
    """
    Simple music player backed by python-vlc.

    Example:
        player = MusicPlayer("/path/to/music")
        print(player.list_songs())
        player.play(0)               # play first song
        player.pause()
        player.resume()
        player.stop()
    """

    def __init__(self, music_dir: str):
        """
        Initialize player and scan music_dir for supported audio files.

        Parameters
        ----------
        music_dir : str
            Directory containing local music files.
        """
        if vlc is None:
            raise RuntimeError("python-vlc is required for MusicPlayer. Install with `pip install python-vlc`.")
        self.music_dir = os.path.abspath(music_dir)
        self._songs: List[str] = []
        self._scan_music_dir()
        self._player: Optional["vlc.MediaPlayer"] = None
        self._current_index: Optional[int] = None
        self._lock = threading.Lock()

    def _scan_music_dir(self) -> None:
        self._songs = []
        if not os.path.isdir(self.music_dir):
            return
        for entry in sorted(os.listdir(self.music_dir)):
            path = os.path.join(self.music_dir, entry)
            if os.path.isfile(path) and entry.lower().endswith(AUDIO_EXTS):
                self._songs.append(path)

    def list_songs(self) -> List[str]:
        """
        Return list of song basenames in the music directory.
        """
        with self._lock:
            return [os.path.basename(p) for p in self._songs]

    def _resolve_song(self, song_name_or_index: Union[int, str]) -> int:
        """
        Resolve a user-supplied index or name (or substring) to a song index.

        Returns index into self._songs or raises ValueError if not found.
        """
        with self._lock:
            if isinstance(song_name_or_index, int):
                if 0 <= song_name_or_index < len(self._songs):
                    return song_name_or_index
                raise ValueError(f"Index out of range: {song_name_or_index}")
            # try numeric string
            try:
                idx = int(song_name_or_index)  # type: ignore[arg-type]
                return self._resolve_song(idx)
            except Exception:
                pass
            # exact name (case-insensitive)
            name = str(song_name_or_index).lower()
            for i, p in enumerate(self._songs):
                if os.path.basename(p).lower() == name:
                    return i
            # substring search
            candidates = [i for i, p in enumerate(self._songs) if name in os.path.basename(p).lower()]
            if candidates:
                return candidates[0]
            raise ValueError(f"Song not found: {song_name_or_index}")

    def play(self, song_name_or_index: Union[int, str]) -> None:
        """
        Play a song by index or by name/subtring. Stops currently playing track.
        """
        if not self._songs:
            raise RuntimeError(f"No songs found in {self.music_dir}")
        idx = self._resolve_song(song_name_or_index)
        path = self._songs[idx]
        with self._lock:
            # stop previous
            try:
                if self._player:
                    self._player.stop()
            except Exception:
                pass
            # create new player and play
            try:
                self._player = vlc.MediaPlayer(path)
                self._player.play()
                # small delay to allow playback to start and metadata to populate
                time.sleep(0.1)
                self._current_index = idx
            except Exception as e:
                self._player = None
                self._current_index = None
                raise RuntimeError(f"Failed to play {path}: {e}") from e

    def pause(self) -> None:
        """
        Pause playback (if playing).
        """
        with self._lock:
            if self._player is None:
                return
            try:
                # vlc.MediaPlayer.pause() toggles pause; ensure it's paused
                self._player.pause()
            except Exception:
                pass

    def resume(self) -> None:
        """
        Resume playback (if paused).
        """
        with self._lock:
            if self._player is None:
                return
            try:
                # calling play() will resume if paused
                self._player.play()
            except Exception:
                pass

    def stop(self) -> None:
        """
        Stop playback and reset current track.
        """
        with self._lock:
            if self._player is None:
                return
            try:
                self._player.stop()
            except Exception:
                pass
            finally:
                self._player = None
                self._current_index = None

    def current_song(self) -> Optional[dict]:
        """
        Return metadata for the currently playing song, or None.

        Metadata includes: index, name, path, title (if available), artist (if available).
        """
        with self._lock:
            if self._current_index is None or self._current_index >= len(self._songs):
                return None
            path = self._songs[self._current_index]
            meta = {"index": self._current_index, "name": os.path.basename(path), "path": path}
            try:
                media = vlc.Media(path)
                # attempt to fetch common metadata (Title, Artist)
                title = media.get_meta(vlc.Meta.Title) if hasattr(vlc, "Meta") else None
                artist = media.get_meta(vlc.Meta.Artist) if hasattr(vlc, "Meta") else None
                if title:
                    meta["title"] = title
                if artist:
                    meta["artist"] = artist
            except Exception:
                pass
            return meta


if __name__ == "__main__":
    """
    Quick example:
      python3 /workspaces/Vexa/src/modules/music_player.py /path/to/music

    The script will list songs, play the first one for 5 seconds, print metadata, then stop.
    """
    import sys
    import time

    music_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "music")
    player = None
    try:
        player = MusicPlayer(music_dir)
    except RuntimeError as e:
        print("MusicPlayer not available:", e)
        sys.exit(2)

    songs = player.list_songs()
    print("Found songs:", songs)
    if not songs:
        print("No songs to play. Please add audio files to:", music_dir)
        sys.exit(0)

    try:
        player.play(0)
        print("Playing:", player.current_song())
        time.sleep(5)
        player.pause()
        print("Paused. Sleeping 2s.")
        time.sleep(2)
        player.resume()
        print("Resumed. Sleeping 3s.")
        time.sleep(3)
    finally:
        if player:
            player.stop()
            print("Stopped.")