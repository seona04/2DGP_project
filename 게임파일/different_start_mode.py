"""Wait for the player to click the evidence-game start button."""

from pathlib import Path

from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BUTTON_LEFT,
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEMOTION,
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
BACKGROUND_FILE = "different_game_start_background.png"
START_BUTTON_FILE = "different_game_start_button.png"
START_BUTTON_REGION = (400, 80, 480, 160)
HOVER_BUTTON_SIZE = (500, 167)


def _contains_button(mouse_x, mouse_y):
    center_x, center_y, width, height = START_BUTTON_REGION
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def run():
    asset_dir = Path(__file__).resolve().parent
    background = load_image(str(asset_dir / BACKGROUND_FILE))
    start_button = load_image(str(asset_dir / START_BUTTON_FILE))
    blend_result = SDL_SetTextureBlendMode(
        start_button.texture, SDL_BLENDMODE_BLEND
    )
    if blend_result != 0:
        raise RuntimeError(
            f"Could not enable start-button alpha blending: SDL error {blend_result}"
        )

    hovered = False
    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
                return "title_ui"
            if event.type == SDL_MOUSEMOTION:
                hovered = _contains_button(event.x, event.y)
            elif (
                event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
                and _contains_button(event.x, event.y)
            ):
                return "different_game"

        clear_canvas()
        background.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        button_width, button_height = (
            HOVER_BUTTON_SIZE
            if hovered
            else (START_BUTTON_REGION[2], START_BUTTON_REGION[3])
        )
        start_button.draw(
            START_BUTTON_REGION[0],
            START_BUTTON_REGION[1],
            button_width,
            button_height,
        )
        update_canvas()
        delay(0.01)
