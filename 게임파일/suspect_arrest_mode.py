"""Suspect selection screen shown after the investigation ends."""

from pathlib import Path

from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_KEYDOWN,
    SDL_MOUSEBUTTONDOWN,
    SDL_MOUSEMOTION,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    SDLK_ESCAPE,
    clear_canvas,
    delay,
    get_events,
    load_font,
    load_image,
    update_canvas,
)


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
BACKGROUND_FILE = "investigation_complete.png"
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


def _load_korean_font(size):
    asset_dir = Path(__file__).resolve().parent
    candidates = (
        asset_dir / "malgun.ttf",
        Path("C:/Windows/Fonts/malgun.ttf"),
        Path("C:/Windows/Fonts/NanumGothic.ttf"),
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return load_font(str(candidate), size)
    raise FileNotFoundError(
        "한국어 용의자 선택 화면에 사용할 글꼴을 찾지 못했습니다."
    )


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


def _draw_centered_text(font, center_x, y, text, font_size, color):
    text_width = sum(
        font_size * (0.55 if character.isspace() else 1)
        for character in text
    )
    x = center_x - text_width / 2
    font.draw(x + 1, y - 1, text, (18, 10, 18))
    font.draw(x, y, text, color)


def run():
    asset_dir = Path(__file__).resolve().parent
    background = load_image(str(asset_dir / BACKGROUND_FILE))
    suspect_images = [
        load_image(str(asset_dir / image_name))
        for _suspect_id, image_name in SUSPECTS
    ]
    profile_images = [
        load_image(str(asset_dir / image_name))
        for image_name in PROFILE_IMAGES
    ]
    for image in (*suspect_images, *profile_images):
        result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
        if result != 0:
            raise RuntimeError(
                f"용의자 이름 이미지 알파 블렌딩 설정 실패: {result}"
            )

    title_font = _load_korean_font(24)
    hovered_index = None

    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
                return "title_ui"
            if event.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN):
                hovered_index = _button_at(event.x, event.y)

        clear_canvas()
        background.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        _draw_centered_text(
            title_font,
            CANVAS_WIDTH // 2,
            530,
            "범인으로 의심되는 사람을 선택하세요",
            24,
            (255, 225, 156),
        )

        if hovered_index is not None:
            profile_width, profile_height = PROFILE_DRAW_SIZE
            profile_images[hovered_index].draw(
                CANVAS_WIDTH // 2,
                CANVAS_HEIGHT // 2,
                profile_width,
                profile_height,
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

        update_canvas()
        delay(0.01)
