from pathlib import Path

import different_game1_after_mode
from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BUTTON_LEFT,
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    SDLK_ESCAPE,
    SDLK_SPACE,
    clear_canvas,
    delay,
    get_events,
    load_image,
    update_canvas,
)
from timer_ui import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    TIMER_FRAME_COUNT,
    draw_timer_frame,
    prepare_timer_sprite,
)


NEXT_BUTTON_REGION = (700, 55, 160, 34)


def _clicked_next_button(mouse_x, mouse_y):
    center_x, center_y, width, height = NEXT_BUTTON_REGION
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def run():
    result = different_game1_after_mode.LAST_RESULT
    expected_regions = frozenset(different_game1_after_mode.CLICK_REGIONS)
    if (
        result is None
        or not result.get("success")
        or result.get("found_regions") != expected_regions
    ):
        return "title_ui"

    image = load_image(
        str(Path(__file__).with_name("different_game2_before.png"))
    )
    timer_sprite = load_image(
        str(Path(__file__).with_name("timer_animation_sprite.png"))
    )
    prepare_timer_sprite(timer_sprite)
    next_button = load_image(str(Path(__file__).with_name("button_start.png")))
    result = SDL_SetTextureBlendMode(next_button.texture, SDL_BLENDMODE_BLEND)
    if result != 0:
        raise RuntimeError(
            f"Could not enable next button alpha blending: SDL error {result}"
        )

    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    return "exit"
                if event.key == SDLK_SPACE:
                    return "npc_investigation"
            if (
                event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
                and _clicked_next_button(event.x, event.y)
            ):
                return "npc_investigation"

        clear_canvas()
        image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        draw_timer_frame(timer_sprite, TIMER_FRAME_COUNT - 1)
        center_x, center_y, width, height = NEXT_BUTTON_REGION
        next_button.draw(center_x, center_y, width, height)
        update_canvas()
        delay(0.01)
