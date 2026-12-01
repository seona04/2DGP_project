sfx_enabled = True
bgm_enabled = True

MIXER_MAX_VOLUME = 128
GAME_AUDIO_VOLUME = 64
INVESTIGATION_BGM_VOLUME = 32


def apply_bgm_volume(volume=GAME_AUDIO_VOLUME):
    if not bgm_enabled:
        return

    from sdl2.sdlmixer import Mix_VolumeMusic

    volume = max(0, min(MIXER_MAX_VOLUME, int(volume)))
    Mix_VolumeMusic(volume)


def apply_sfx_volume():
    if not sfx_enabled:
        return

    from sdl2.sdlmixer import Mix_Volume

    Mix_Volume(-1, GAME_AUDIO_VOLUME)


def set_sfx_enabled(enabled):
    global sfx_enabled

    enabled = bool(enabled)
    if sfx_enabled and not enabled:
        from sdl2.sdlmixer import Mix_HaltChannel

        Mix_HaltChannel(-1)
    sfx_enabled = enabled


def set_bgm_enabled(enabled):
    global bgm_enabled

    enabled = bool(enabled)
    if bgm_enabled and not enabled:
        from sdl2.sdlmixer import Mix_HaltMusic

        Mix_HaltMusic()
    bgm_enabled = enabled
