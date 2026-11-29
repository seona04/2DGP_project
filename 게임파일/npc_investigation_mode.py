from pathlib import Path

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
EXIT_BUTTON_REGION = (700, 55, 160, 34)


def _clicked_exit_button(mouse_x, mouse_y):
    center_x, center_y, width, height = EXIT_BUTTON_REGION
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def run():
    # Temporary route target; NPC positions and interactions remain unspecified.
    image = load_image(str(Path(__file__).with_name("before.png")))
    exit_button = load_image(str(Path(__file__).with_name("button_exit.png")))
    result = SDL_SetTextureBlendMode(exit_button.texture, SDL_BLENDMODE_BLEND)
    if result != 0:
        raise RuntimeError(
            f"Could not enable exit button alpha blending: SDL error {result}"
        )

    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
                return "title_ui"
            if (
                event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
                and _clicked_exit_button(event.x, event.y)
            ):
                return "title_ui"

        clear_canvas()
        image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        center_x, center_y, width, height = EXIT_BUTTON_REGION
        exit_button.draw(center_x, center_y, width, height)
        update_canvas()
        delay(0.01)
