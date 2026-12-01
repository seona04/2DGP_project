"""Present the illustrated explanation of the pocket-watch theft."""

from pathlib import Path
from time import monotonic

import story_music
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


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
DIALOGUE_CENTER = (CANVAS_WIDTH // 2, 90)
SCENE_TRANSITION_SECONDS = 0.3
SCENES = (
    ("explanation_scene_01_night.png", "explanation_dialogue_01.png"),
    ("explanation_scene_02_alice.png", "explanation_dialogue_02.png"),
    ("explanation_scene_03_repair.png", "explanation_dialogue_03.png"),
    ("explanation_scene_04_theft.png", "explanation_dialogue_04.png"),
    ("explanation_scene_05_testimony.png", "explanation_dialogue_05.png"),
    ("explanation_scene_06_reveal.png", "explanation_dialogue_06.png"),
)


def _enable_alpha(image, label):
    result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
    if result != 0:
        raise RuntimeError(
            f"Could not enable alpha blending for {label}: SDL error {result}"
        )


def run():
    story_music.start()
    try:
        return _run_explanation()
    finally:
        story_music.stop()


def _run_explanation():
    asset_dir = Path(__file__).resolve().parent
    scenes = []
    for scene_file, dialogue_file in SCENES:
        scene_image = load_image(str(asset_dir / scene_file))
        dialogue_image = load_image(str(asset_dir / dialogue_file))
        _enable_alpha(scene_image, scene_file)
        _enable_alpha(dialogue_image, dialogue_file)
        scenes.append((scene_image, dialogue_image))

    scene_index = 0
    fade_in_started = monotonic()
    fade_out_started = None

    while True:
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
                return "title_ui"
            if fade_out_started is None and (
                (
                    event.type == SDL_KEYDOWN
                    and event.key == SDLK_SPACE
                )
                or (
                    event.type == SDL_MOUSEBUTTONDOWN
                    and event.button == SDL_BUTTON_LEFT
                )
            ):
                fade_out_started = monotonic()

        now = monotonic()
        if fade_out_started is None:
            opacity = min(
                (now - fade_in_started) / SCENE_TRANSITION_SECONDS,
                1.0,
            )
        else:
            opacity = max(
                1.0 - (now - fade_out_started) / SCENE_TRANSITION_SECONDS,
                0.0,
            )

        scene_image, dialogue_image = scenes[scene_index]
        clear_canvas()
        scene_image.opacify(opacity)
        scene_image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        dialogue_image.opacify(opacity)
        dialogue_image.draw(
            DIALOGUE_CENTER[0],
            DIALOGUE_CENTER[1],
            CANVAS_WIDTH,
            180,
        )
        scene_image.opacify(1.0)
        dialogue_image.opacify(1.0)
        update_canvas()

        if fade_out_started is not None and opacity <= 0.0:
            if scene_index == len(scenes) - 1:
                return "game_ending"
            scene_index += 1
            fade_in_started = monotonic()
            fade_out_started = None

        delay(0.01)
