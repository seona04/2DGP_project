from pathlib import Path

import audio_settings
import title_music
from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BUTTON_LEFT,
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    SDLK_ESCAPE,
    clear_canvas,
    delay,
    get_events,
    load_image,
    update_canvas,
)


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
TOGGLE_FRAME_COUNT = 2
TOGGLE_DRAW_WIDTH = 340
TOGGLE_DRAW_HEIGHT = 170
SFX_TOGGLE_CENTER = (400, 360)
BGM_TOGGLE_CENTER = (400, 240)
TOGGLE_CLICK_SIZE = (320, 80)
CLOSE_BUTTON_REGION = (650, 470, 48, 46)


def _enable_alpha(image, label):
    result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
    if result != 0:
        raise RuntimeError(
            f"Could not enable texture alpha blending for {label}: SDL error {result}"
        )


def _contains_click(center, size, mouse_x, mouse_y):
    center_x, center_y = center
    width, height = size
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def _draw_toggle(image, enabled, center):
    if image.w % TOGGLE_FRAME_COUNT:
        raise RuntimeError("Sound toggle sprite sheet must contain two equal frames")

    frame_width = image.w // TOGGLE_FRAME_COUNT
    frame_index = 0 if enabled else 1
    center_x, center_y = center
    image.clip_draw(
        frame_index * frame_width,
        0,
        frame_width,
        image.h,
        center_x,
        center_y,
        TOGGLE_DRAW_WIDTH,
        TOGGLE_DRAW_HEIGHT,
    )


def _draw_screen(background, sfx_toggle, bgm_toggle, close_button):
    clear_canvas()
    background.draw(
        CANVAS_WIDTH // 2,
        CANVAS_HEIGHT // 2,
        CANVAS_WIDTH,
        CANVAS_HEIGHT,
    )
    _draw_toggle(sfx_toggle, audio_settings.sfx_enabled, SFX_TOGGLE_CENTER)
    _draw_toggle(bgm_toggle, audio_settings.bgm_enabled, BGM_TOGGLE_CENTER)
    close_button.draw(*CLOSE_BUTTON_REGION)


def run():
    title_music.start()
    background = load_image(
        str(Path(__file__).with_name("sound_settings_background.png"))
    )
    sfx_toggle = load_image(
        str(Path(__file__).with_name("sound_effects_toggle.png"))
    )
    bgm_toggle = load_image(
        str(Path(__file__).with_name("background_music_toggle.png"))
    )
    close_button = load_image(
        str(Path(__file__).with_name("button_close_overlay.png"))
    )
    for image, label in (
        (sfx_toggle, "sound-effects toggle"),
        (bgm_toggle, "background-music toggle"),
        (close_button, "close button"),
    ):
        _enable_alpha(image, label)

    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
                return "title_ui"
            if (
                event.type != SDL_MOUSEBUTTONDOWN
                or event.button != SDL_BUTTON_LEFT
            ):
                continue

            if _contains_click(
                SFX_TOGGLE_CENTER, TOGGLE_CLICK_SIZE, event.x, event.y
            ):
                audio_settings.set_sfx_enabled(
                    not audio_settings.sfx_enabled
                )
            elif _contains_click(
                BGM_TOGGLE_CENTER, TOGGLE_CLICK_SIZE, event.x, event.y
            ):
                audio_settings.set_bgm_enabled(
                    not audio_settings.bgm_enabled
                )
                if audio_settings.bgm_enabled:
                    title_music.start()
                else:
                    title_music.stop()
            elif _contains_click(
                CLOSE_BUTTON_REGION[:2],
                CLOSE_BUTTON_REGION[2:],
                event.x,
                event.y,
            ):
                return "title_ui"

        _draw_screen(background, sfx_toggle, bgm_toggle, close_button)
        update_canvas()
        delay(0.01)
