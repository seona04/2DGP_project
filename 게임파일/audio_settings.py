sfx_enabled = True
bgm_enabled = True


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
