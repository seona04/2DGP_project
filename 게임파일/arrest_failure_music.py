"""Loop the failure music while the failed arrest result is on screen."""

from pathlib import Path

import audio_settings
from pico2d import load_music


_music = None
_is_playing = False


def start():
    global _music, _is_playing

    if not audio_settings.bgm_enabled:
        return

    if _music is None:
        music_path = Path(__file__).with_name("arrest_failure_music.mp3")
        _music = load_music(str(music_path))

    audio_settings.apply_bgm_volume()
    if not _is_playing:
        _music.repeat_play()
        _is_playing = True


def stop():
    global _is_playing

    if _music is not None and _is_playing:
        _music.stop()
        _is_playing = False
