from pathlib import Path

import audio_settings
from pico2d import load_wav


_sound = None


def play():
    global _sound

    if not audio_settings.sfx_enabled:
        return

    if _sound is None:
        sound_path = Path(__file__).with_name("difference_found.mp3")
        _sound = load_wav(str(sound_path))

    audio_settings.apply_sfx_volume()
    _sound.play()
