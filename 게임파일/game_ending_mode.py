"""Display the final thank-you screen after the case explanation."""

from pathlib import Path
from time import monotonic

import title_music
from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BUTTON_LEFT,
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    clear_canvas,
    delay,
    get_events,
    load_image,
    update_canvas,
)


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
ENDING_IMAGE_FILE = "game_ending.png"
FADE_IN_SECONDS = 0.6


def run():
    title_music.start()
    image_path = Path(__file__).with_name(ENDING_IMAGE_FILE)
    ending_image = load_image(str(image_path))
    blend_result = SDL_SetTextureBlendMode(
        ending_image.texture, SDL_BLENDMODE_BLEND
    )
    if blend_result != 0:
        raise RuntimeError(
            f"Could not enable ending image alpha blending: {blend_result}"
        )

    fade_started = monotonic()
    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN:
                return "title_ui"
            if (
                event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
            ):
                return "title_ui"

        opacity = min((monotonic() - fade_started) / FADE_IN_SECONDS, 1.0)
        clear_canvas()
        ending_image.opacify(opacity)
        ending_image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        ending_image.opacify(1.0)
        update_canvas()
        delay(0.01)
