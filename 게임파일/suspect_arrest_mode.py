"""Suspect selection screen shown after the investigation ends."""

from pathlib import Path
from time import monotonic

import suspect_arrest_music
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
BACKGROUND_FILE = "investigation_complete.png"
TITLE_IMAGE_FILE = "suspect_arrest_title.png"
SELECT_BUTTON_IMAGE_FILE = "suspect_select_button.png"
SUSPECTS = (
    ("alice", "suspect_alice.png"),
    ("lucas", "suspect_lucas.png"),
    ("noah", "suspect_noah.png"),
)
PROFILE_IMAGES = (
    "suspect_profile_alice.png",
    "suspect_profile_lucas.png",
    "suspect_profile_noah.png",
)
SUSPECT_BUTTONS = (
    (140, 66, 230, 82),
    (400, 66, 230, 82),
    (660, 66, 230, 82),
)
BUTTON_DRAW_SIZE = (220, 78)
BUTTON_HOVER_DRAW_SIZE = (238, 84)
PROFILE_DRAW_SIZE = (720, 360)
# The names are part of the profile images. Each tuple stores the source
# rectangle containing that name and a blank patch from the same name plaque.
PROFILE_NAME_CLIPS = (
    (339, 78, 458),
    (339, 78, 458),
    (339, 54, 480),
)
PROFILE_NAME_CLIP_TOP = 68
PROFILE_NAME_CLIP_HEIGHT = 25
PROFILE_NAME_CENTER_X = 446
SELECT_BUTTON_REGION = (615, 197, 108, 40)
SELECT_BUTTON_DRAW_SIZE = (100, 36)
SELECT_BUTTON_HOVER_SIZE = (108, 40)
TRANSITION_DURATION = 0.45
SELECTED_SUSPECT_ID = None


def _button_at(mouse_x, mouse_y):
    for index, (center_x, center_y, width, height) in enumerate(
        SUSPECT_BUTTONS
    ):
        left = center_x - width / 2
        right = center_x + width / 2
        top = CANVAS_HEIGHT - center_y - height / 2
        bottom = CANVAS_HEIGHT - center_y + height / 2
        if left <= mouse_x < right and top <= mouse_y < bottom:
            return index
    return None


def _contains_region(region, mouse_x, mouse_y):
    center_x, center_y, width, height = region
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def _draw_profile(image, profile_index):
    draw_width, draw_height = PROFILE_DRAW_SIZE
    draw_left = CANVAS_WIDTH / 2 - draw_width / 2
    draw_bottom = CANVAS_HEIGHT / 2 - draw_height / 2
    scale_x = draw_width / image.w
    scale_y = draw_height / image.h
    name_x, name_width, blank_x = PROFILE_NAME_CLIPS[profile_index]
    name_center_x = name_x + name_width / 2
    source_y = image.h - PROFILE_NAME_CLIP_TOP - PROFILE_NAME_CLIP_HEIGHT

    image.draw(CANVAS_WIDTH // 2, CANVAS_HEIGHT // 2, draw_width, draw_height)

    # Cover the baked-in, left-aligned name with a clean patch from its plaque.
    image.clip_draw(
        blank_x,
        source_y,
        name_width,
        PROFILE_NAME_CLIP_HEIGHT,
        draw_left + name_center_x * scale_x,
        draw_bottom + (source_y + PROFILE_NAME_CLIP_HEIGHT / 2) * scale_y,
        name_width * scale_x,
        PROFILE_NAME_CLIP_HEIGHT * scale_y,
    )

    # Reuse the original lettering and move it to the plaque's center.
    image.clip_draw(
        name_x,
        source_y,
        name_width,
        PROFILE_NAME_CLIP_HEIGHT,
        draw_left + PROFILE_NAME_CENTER_X * scale_x,
        draw_bottom + (source_y + PROFILE_NAME_CLIP_HEIGHT / 2) * scale_y,
        name_width * scale_x,
        PROFILE_NAME_CLIP_HEIGHT * scale_y,
    )


def run():
    suspect_arrest_music.start()
    try:
        return _run_suspect_arrest()
    finally:
        suspect_arrest_music.stop()


def _run_suspect_arrest():
    global SELECTED_SUSPECT_ID

    asset_dir = Path(__file__).resolve().parent
    background = load_image(str(asset_dir / BACKGROUND_FILE))
    title_image = load_image(str(asset_dir / TITLE_IMAGE_FILE))
    select_button_image = load_image(
        str(asset_dir / SELECT_BUTTON_IMAGE_FILE)
    )
    fade_overlay = load_image(str(asset_dir / "pause_dim.png"))
    suspect_images = [
        load_image(str(asset_dir / image_name))
        for _suspect_id, image_name in SUSPECTS
    ]
    profile_images = [
        load_image(str(asset_dir / image_name))
        for image_name in PROFILE_IMAGES
    ]
    for image in (
        *suspect_images,
        *profile_images,
        title_image,
        select_button_image,
        fade_overlay,
    ):
        result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
        if result != 0:
            raise RuntimeError(
                f"용의자 이름 이미지 알파 블렌딩 설정 실패: {result}"
            )

    hovered_index = None
    active_profile_index = None
    select_button_hovered = False
    next_mode = None
    transition_started = None
    SELECTED_SUSPECT_ID = None

    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if transition_started is not None:
                continue
            if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
                return "title_ui"
            if event.type == SDL_MOUSEMOTION:
                hovered_index = _button_at(event.x, event.y)
                if hovered_index is not None:
                    active_profile_index = hovered_index
                select_button_hovered = (
                    active_profile_index is not None
                    and _contains_region(
                        SELECT_BUTTON_REGION, event.x, event.y
                    )
                )
            elif event.type == SDL_MOUSEBUTTONDOWN:
                hovered_index = _button_at(event.x, event.y)
                if hovered_index is not None:
                    active_profile_index = hovered_index
                elif (
                    event.button == SDL_BUTTON_LEFT
                    and active_profile_index is not None
                    and _contains_region(
                        SELECT_BUTTON_REGION, event.x, event.y
                    )
                ):
                    SELECTED_SUSPECT_ID = SUSPECTS[active_profile_index][0]
                    next_mode = "suspect_arrest_result"
                    transition_started = monotonic()
                    continue
                select_button_hovered = (
                    active_profile_index is not None
                    and _contains_region(
                        SELECT_BUTTON_REGION, event.x, event.y
                    )
                )

        clear_canvas()
        background.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        title_image.draw(
            CANVAS_WIDTH // 2,
            530,
            600,
            50,
        )

        if active_profile_index is not None:
            _draw_profile(
                profile_images[active_profile_index], active_profile_index
            )
            button_width, button_height = (
                SELECT_BUTTON_HOVER_SIZE
                if select_button_hovered
                else SELECT_BUTTON_DRAW_SIZE
            )
            select_button_image.draw(
                SELECT_BUTTON_REGION[0],
                SELECT_BUTTON_REGION[1],
                button_width,
                button_height,
            )

        for index, image in enumerate(suspect_images):
            if hovered_index is None:
                width, height = BUTTON_DRAW_SIZE
                opacity = 1.0
            elif index == hovered_index:
                width, height = BUTTON_HOVER_DRAW_SIZE
                opacity = 1.0
            else:
                width, height = BUTTON_DRAW_SIZE
                opacity = 0.58
            center_x, center_y, _hit_width, _hit_height = SUSPECT_BUTTONS[index]
            image.opacify(opacity)
            image.draw(center_x, center_y, width, height)
            image.opacify(1.0)

        transition_progress = 0.0
        if transition_started is not None:
            transition_progress = min(
                (monotonic() - transition_started) / TRANSITION_DURATION,
                1.0,
            )
            fade_overlay.opacify(transition_progress)
            for _ in range(6):
                fade_overlay.draw(
                    CANVAS_WIDTH // 2,
                    CANVAS_HEIGHT // 2,
                    CANVAS_WIDTH,
                    CANVAS_HEIGHT,
                )
            fade_overlay.opacify(1.0)

        update_canvas()
        if transition_progress >= 1.0:
            return next_mode
        delay(0.01)
