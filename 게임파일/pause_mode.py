from pathlib import Path

from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BUTTON_LEFT,
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    SDLK_ESCAPE,
    SDLK_SPACE,
    delay,
    get_events,
    load_image,
    update_canvas,
)


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600

PAUSE_LABEL_REGION = (400, 420, 300, 91)
RETURN_TITLE_REGION = (400, 315, 360, 78)
QUIT_GAME_REGION = (400, 220, 360, 78)


def _contains_click(region, mouse_x, mouse_y):
    center_x, center_y, width, height = region
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def _enable_alpha(image, label):
    result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
    if result != 0:
        raise RuntimeError(
            f"Could not enable alpha blending for {label}: SDL error {result}"
        )


def run(draw_background):
    assets = {
        "dim": load_image(str(Path(__file__).with_name("pause_dim.png"))),
        "label": load_image(str(Path(__file__).with_name("button_pause.png"))),
        "return_title": load_image(
            str(Path(__file__).with_name("pause_return_title.png"))
        ),
        "quit_game": load_image(
            str(Path(__file__).with_name("pause_quit_game.png"))
        ),
    }
    for name, image in assets.items():
        _enable_alpha(image, name)

    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    return "exit"
                if event.key == SDLK_SPACE:
                    return "resume"
            if event.type == SDL_MOUSEBUTTONDOWN:
                if (
                    event.button == SDL_BUTTON_LEFT
                    and _contains_click(
                        RETURN_TITLE_REGION, event.x, event.y
                    )
                ):
                    return "title_ui"
                if (
                    event.button == SDL_BUTTON_LEFT
                    and _contains_click(QUIT_GAME_REGION, event.x, event.y)
                ):
                    return "exit"
                return "resume"

        draw_background()
        assets["dim"].draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        center_x, center_y, width, height = PAUSE_LABEL_REGION
        assets["label"].draw(center_x, center_y, width, height)
        center_x, center_y, width, height = RETURN_TITLE_REGION
        assets["return_title"].draw(center_x, center_y, width, height)
        center_x, center_y, width, height = QUIT_GAME_REGION
        assets["quit_game"].draw(center_x, center_y, width, height)
        update_canvas()
        delay(0.01)
