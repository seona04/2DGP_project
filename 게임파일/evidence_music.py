from pathlib import Path

import audio_settings
from pico2d import load_music


_music = None
_is_playing = False
_is_paused = False


def start():
    global _music, _is_playing, _is_paused

    if not audio_settings.bgm_enabled:
        return

    if _music is None:
        music_path = Path(__file__).with_name("evidence_music.mp3")
        _music = load_music(str(music_path))

    audio_settings.apply_bgm_volume()
    if not _is_playing and not _is_paused:
        _music.repeat_play()
        _is_playing = True


def pause():
    global _is_playing, _is_paused

    if _music is not None and _is_playing:
        pause_method = getattr(_music, "pause", None)
        if callable(pause_method):
            pause_method()
        else:
            from sdl2.sdlmixer import Mix_PauseMusic

            Mix_PauseMusic()
        _is_playing = False
        _is_paused = True


def resume():
    global _is_playing, _is_paused

    if _music is not None and _is_paused:
        resume_method = getattr(_music, "resume", None)
        if callable(resume_method):
            resume_method()
        else:
            from sdl2.sdlmixer import Mix_ResumeMusic

            Mix_ResumeMusic()
        _is_playing = True
        _is_paused = False


def stop():
    global _is_playing, _is_paused

    if _music is not None and (_is_playing or _is_paused):
        _music.stop()
        _is_playing = False
        _is_paused = False
