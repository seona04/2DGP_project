"""Show the arrest result for the selected suspect."""

from pathlib import Path
from time import monotonic

import arrest_failure_music
import arrest_success_sound
from pico2d import (
    SDL_BLENDMODE_BLEND,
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
SUCCESS_IMAGE_FILE = "suspect_result_success.png"
FAILURE_IMAGE_FILE = "suspect_result_failure.png"
TRANSITION_DURATION = 0.45
RESULT_DISPLAY_SECONDS = 3.0


def run(selected_suspect_id):
    if selected_suspect_id == "lucas":
        arrest_success_sound.play()
    elif selected_suspect_id in ("noah", "alice"):
        arrest_failure_music.start()

    try:
        return _run_result_screen(selected_suspect_id)
    finally:
        if selected_suspect_id in ("noah", "alice"):
            arrest_failure_music.stop()


def _run_result_screen(selected_suspect_id):
    asset_dir = Path(__file__).resolve().parent
    image_file = (
        SUCCESS_IMAGE_FILE
        if selected_suspect_id == "lucas"
        else FAILURE_IMAGE_FILE
    )
    result_image = load_image(str(asset_dir / image_file))
    blend_result = SDL_SetTextureBlendMode(
        result_image.texture, SDL_BLENDMODE_BLEND
    )
    if blend_result != 0:
        raise RuntimeError(
            f"Could not enable result image alpha blending: {blend_result}"
        )

    result_started = monotonic()
    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"

        clear_canvas()
        elapsed = monotonic() - result_started
        if elapsed < TRANSITION_DURATION:
            opacity = elapsed / TRANSITION_DURATION
        elif elapsed < TRANSITION_DURATION + RESULT_DISPLAY_SECONDS:
            opacity = 1.0
        else:
            opacity = max(
                1.0 - (elapsed - TRANSITION_DURATION - RESULT_DISPLAY_SECONDS)
                / TRANSITION_DURATION,
                0.0,
            )
        result_image.opacify(opacity)
        result_image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        result_image.opacify(1.0)
        update_canvas()
        if elapsed >= 2 * TRANSITION_DURATION + RESULT_DISPLAY_SECONDS:
            return "explanation"
        delay(0.01)
