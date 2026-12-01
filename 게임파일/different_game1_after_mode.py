from math import sin
from pathlib import Path
from time import monotonic

import evidence_music
import difference_found_sound
import item_use_sound

from pico2d import (
    SDL_BUTTON_LEFT,
    SDL_BLENDMODE_BLEND,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    clear_canvas,
    delay,
    get_events,
    load_image,
    update_canvas,
)
from timer_ui import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    TIMER_COLUMNS,
    TIMER_DURATION,
    TIMER_DURATION_FRAMES,
    TIMER_FPS,
    TIMER_FRAME_COUNT,
    TIMER_LEFT_MARGIN,
    TIMER_ROWS,
    TIMER_TOP_MARGIN,
    TIMER_WIDTH,
    draw_timer_frame,
    prepare_timer_sprite,
)


ITEM_GAP = 0
ITEM_COUNT_START = 2
ITEM_TIME_BONUS_SECONDS = 30
ITEM_TIME_BONUS_FRAMES = ITEM_TIME_BONUS_SECONDS * TIMER_FPS
ITEM_COUNT_X_OFFSETS = {"hint": 0.20, "timer": 0.12}
# Each full-scene frame already contains its matching display case and pocketwatch.
BACKGROUND_FRAME_COUNT = 6
FRAME_DURATION = 1.0 / TIMER_FPS
ANIMATION_SCHEDULE = {
    # Role-based inference: Alice adjusts the painting; Lucas uses the toolbox,
    # screws, case, and glove while stealing Edward's watch. Noah remains a
    # witness because no current sprite maps to an action for him. Reverse order:
    # glove on departure -> watch/case -> screws -> toolbox -> shop arrangement.
    "glove": (0 * TIMER_FPS, 3 * TIMER_FPS),
    "display_case": (8 * TIMER_FPS, 8 * TIMER_FPS),
    "screws": (21 * TIMER_FPS, 4 * TIMER_FPS),
    "toolbox": (32 * TIMER_FPS, 6 * TIMER_FPS),
    "painting": (46 * TIMER_FPS, 5 * TIMER_FPS),
}
OBJECT_CENTER_X = 409
OBJECT_CENTER_Y = 227
OBJECT_WIDTH = 236
OBJECT_HEIGHT = 340
PAINTING_FRAME_COUNT = 6
PAINTING_SOURCE_TOP = 210
PAINTING_SOURCE_HEIGHT = 325
PAINTING_CENTER_X = 282
PAINTING_CENTER_Y = 451
PAINTING_WIDTH = 108
PAINTING_HEIGHT = 144
POCKETWATCH_CENTER_X = 409
POCKETWATCH_CENTER_Y = 245
POCKETWATCH_WIDTH = 68
POCKETWATCH_HEIGHT = 58
TOOLBOX_FRAME_COUNT = 6
TOOLBOX_FRAME_WIDTH = 362
TOOLBOX_SOURCE_TOP = 200
TOOLBOX_SOURCE_HEIGHT = 320
TOOLBOX_CENTER_X = 657
TOOLBOX_CENTER_Y = 128
TOOLBOX_WIDTH = 121
TOOLBOX_HEIGHT = 143
SCREW_FRAME_COUNT = 6
SCREW_FRAME_WIDTH = 362
SCREW_SOURCE_TOP = 340
SCREW_SOURCE_HEIGHT = 110
SCREW_CENTER_X = 642
SCREW_CENTER_Y = 50
SCREW_WIDTH = 75
SCREW_HEIGHT = 25
GLOVE_FRAME_COUNT = 5
GLOVE_FRAME_WIDTH = 434
GLOVE_SOURCE_TOP = 250
GLOVE_SOURCE_HEIGHT = 260
GLOVE_CENTER_X = 678
GLOVE_CENTER_Y = 252
GLOVE_WIDTH = 54
GLOVE_HEIGHT = 27
O_MARKER_SIZE = 54
HINT_MARKER_MIN_SIZE = 82
HINT_MARKER_MAX_SIZE = 106
DIFFERENCE_COUNTER_REGION = (110, 55, 198, 90)
DIFFERENCE_COUNTER_DIGIT_CENTER = (98, 55)
DIFFERENCE_COUNTER_DIGIT_SIZE = (62, 36)
DIFFERENCE_COUNTER_DIGIT_COLUMNS = 7
PAUSE_BUTTON_REGION = (768, 563, 52, 70)
PAUSE_RESUME_BUTTON_REGION = (400, 355, 420, 88)
PAUSE_RESTART_BUTTON_REGION = (400, 245, 420, 88)
END_BUTTON_REGION = (650, 550, 192, 36)
RETRY_BUTTON_REGION = (565, 55, 160, 34)
EXIT_BUTTON_REGION = (725, 55, 135, 29)
LAST_RESULT = None
CLICK_REGIONS = {
    "display_case": (
        OBJECT_CENTER_X,
        OBJECT_CENTER_Y,
        OBJECT_WIDTH,
        OBJECT_HEIGHT,
    ),
    "glove": (GLOVE_CENTER_X, GLOVE_CENTER_Y, GLOVE_WIDTH, GLOVE_HEIGHT),
    "painting": (
        PAINTING_CENTER_X,
        PAINTING_CENTER_Y,
        PAINTING_WIDTH,
        PAINTING_HEIGHT,
    ),
    "pocketwatch": (
        POCKETWATCH_CENTER_X,
        POCKETWATCH_CENTER_Y,
        POCKETWATCH_WIDTH,
        POCKETWATCH_HEIGHT,
    ),
    "toolbox": (
        TOOLBOX_CENTER_X,
        TOOLBOX_CENTER_Y,
        TOOLBOX_WIDTH,
        TOOLBOX_HEIGHT,
    ),
    "screws": (SCREW_CENTER_X, SCREW_CENTER_Y, SCREW_WIDTH, SCREW_HEIGHT),
}
ANIMATION_FRAME_COUNTS = {
    "display_case": BACKGROUND_FRAME_COUNT,
    "glove": GLOVE_FRAME_COUNT,
    "painting": PAINTING_FRAME_COUNT,
    "toolbox": TOOLBOX_FRAME_COUNT,
    "screws": SCREW_FRAME_COUNT,
}
CLICK_REGION_REVEAL_FRAMES = {
    "display_case": ("display_case", 1),
    "pocketwatch": ("display_case", 2),
    "glove": ("glove", 1),
    "painting": ("painting", 1),
    "toolbox": ("toolbox", 1),
    "screws": ("screws", 1),
}


def _timer_frame_state(elapsed):
    progress = min(max(elapsed / TIMER_DURATION, 0.0), 1.0)
    frame_position = progress * (TIMER_FRAME_COUNT - 1)
    frame_index = int(frame_position)
    next_frame_index = min(frame_index + 1, TIMER_FRAME_COUNT - 1)
    return frame_index, next_frame_index, frame_position - frame_index


def _animation_frame_index(game_frame, frame_count, animation_name):
    start_frame, duration_frames = ANIMATION_SCHEDULE[animation_name]
    if game_frame < start_frame:
        return 0

    progress_frame = min(game_frame - start_frame, duration_frames)
    return min(
        progress_frame * frame_count // duration_frames,
        frame_count - 1,
    )


def _click_target_is_revealed(game_frame, region_name):
    animation_name, reveal_frame = CLICK_REGION_REVEAL_FRAMES[region_name]
    return (
        _animation_frame_index(
            game_frame,
            ANIMATION_FRAME_COUNTS[animation_name],
            animation_name,
        )
        >= reveal_frame
    )


def _draw_background(sprite, game_frame):
    frame_width = sprite.w // BACKGROUND_FRAME_COUNT
    sprite.clip_draw(
        _animation_frame_index(
            game_frame, BACKGROUND_FRAME_COUNT, "display_case"
        )
        * frame_width,
        0,
        frame_width,
        sprite.h,
        CANVAS_WIDTH // 2,
        CANVAS_HEIGHT // 2,
        CANVAS_WIDTH,
        CANVAS_HEIGHT,
    )


def _draw_glove(sprite, game_frame):
    frame_bottom = sprite.h - GLOVE_SOURCE_TOP - GLOVE_SOURCE_HEIGHT
    sprite.clip_draw(
        _animation_frame_index(game_frame, GLOVE_FRAME_COUNT, "glove")
        * GLOVE_FRAME_WIDTH,
        frame_bottom,
        GLOVE_FRAME_WIDTH,
        GLOVE_SOURCE_HEIGHT,
        GLOVE_CENTER_X,
        GLOVE_CENTER_Y,
        GLOVE_WIDTH,
        GLOVE_HEIGHT,
    )


def _draw_painting(sprite, game_frame):
    frame_width = sprite.w // PAINTING_FRAME_COUNT
    frame_bottom = sprite.h - PAINTING_SOURCE_TOP - PAINTING_SOURCE_HEIGHT
    sprite.clip_draw(
        _animation_frame_index(game_frame, PAINTING_FRAME_COUNT, "painting")
        * frame_width,
        frame_bottom,
        frame_width,
        PAINTING_SOURCE_HEIGHT,
        PAINTING_CENTER_X,
        PAINTING_CENTER_Y,
        PAINTING_WIDTH,
        PAINTING_HEIGHT,
    )


def _draw_toolbox(sprite, game_frame):
    frame_bottom = sprite.h - TOOLBOX_SOURCE_TOP - TOOLBOX_SOURCE_HEIGHT
    sprite.clip_draw(
        _animation_frame_index(game_frame, TOOLBOX_FRAME_COUNT, "toolbox")
        * TOOLBOX_FRAME_WIDTH,
        frame_bottom,
        TOOLBOX_FRAME_WIDTH,
        TOOLBOX_SOURCE_HEIGHT,
        TOOLBOX_CENTER_X,
        TOOLBOX_CENTER_Y,
        TOOLBOX_WIDTH,
        TOOLBOX_HEIGHT,
    )


def _draw_screws(sprite, game_frame):
    frame_bottom = sprite.h - SCREW_SOURCE_TOP - SCREW_SOURCE_HEIGHT
    sprite.clip_draw(
        _animation_frame_index(game_frame, SCREW_FRAME_COUNT, "screws")
        * SCREW_FRAME_WIDTH,
        frame_bottom,
        SCREW_FRAME_WIDTH,
        SCREW_SOURCE_HEIGHT,
        SCREW_CENTER_X,
        SCREW_CENTER_Y,
        SCREW_WIDTH,
        SCREW_HEIGHT,
    )


def _contains_click(region, mouse_x, mouse_y):
    center_x, center_y, width, height = region
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def _marker_center(region_name):
    center_x, center_y, _, _ = CLICK_REGIONS[region_name]
    if region_name == "display_case":
        center_y = OBJECT_CENTER_Y + 83
    return center_x, center_y


def _draw_click_markers(marker, marked_regions):
    for name in CLICK_REGIONS:
        if name not in marked_regions:
            continue
        center_x, center_y = _marker_center(name)
        marker.draw(
            center_x,
            center_y,
            O_MARKER_SIZE,
            O_MARKER_SIZE,
        )


def _draw_hint_marker(marker, region_name, pulse_time):
    if region_name is None:
        return

    center_x, center_y = _marker_center(region_name)
    pulse = (1.0 + sin(pulse_time * 5.0)) / 2.0
    marker_size = HINT_MARKER_MIN_SIZE + (
        HINT_MARKER_MAX_SIZE - HINT_MARKER_MIN_SIZE
    ) * pulse
    marker.opacify(0.76 + 0.24 * pulse)
    marker.draw(center_x, center_y, marker_size, marker_size)
    marker.opacify(1.0)


def _draw_timer(sprite, remaining_seconds):
    visible_remaining = min(max(remaining_seconds, 0.0), TIMER_DURATION)
    elapsed = TIMER_DURATION - visible_remaining
    frame_index, next_frame_index, opacity = _timer_frame_state(elapsed)
    sprite.opacify(1.0)
    draw_timer_frame(sprite, frame_index)
    if next_frame_index != frame_index and opacity > 0:
        sprite.opacify(opacity)
        draw_timer_frame(sprite, next_frame_index)
    sprite.opacify(1.0)


def _enable_alpha(image, label):
    result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
    if result != 0:
        raise RuntimeError(
            f"Could not enable {label} alpha blending: SDL error {result}"
        )


def _timer_item_regions(hint_icon, timer_icon, timer_sprite):
    frame_width = timer_sprite.w // TIMER_COLUMNS
    frame_height = timer_sprite.h // TIMER_ROWS
    item_height = TIMER_WIDTH * frame_height / frame_width
    item_left = TIMER_LEFT_MARGIN + TIMER_WIDTH + ITEM_GAP
    top = TIMER_TOP_MARGIN
    regions = []

    for item in (hint_icon, timer_icon):
        item_width = item_height * item.w / item.h
        regions.append(
            (
                item_left + item_width / 2,
                CANVAS_HEIGHT - top - item_height / 2,
                item_width,
                item_height,
            )
        )
        item_left += item_width + ITEM_GAP
    return tuple(regions)


def _draw_item_count(digit_sprite, region, count, horizontal_offset):
    center_x, center_y, width, _ = region
    frame_width = digit_sprite.w // 3
    count_x = center_x + width * horizontal_offset
    digit_sprite.clip_draw(
        min(max(count, 0), 2) * frame_width,
        0,
        frame_width,
        digit_sprite.h,
        count_x,
        center_y,
        14,
        17,
    )


def _draw_timer_items(
    hint_icon, timer_icon, digit_sprite, item_regions, item_counts
):
    for item, region, item_name in zip(
        (hint_icon, timer_icon),
        item_regions,
        ("hint", "timer"),
    ):
        center_x, center_y, width, height = region
        item.draw(center_x, center_y, width, height)
        _draw_item_count(
            digit_sprite,
            region,
            item_counts[item_name],
            ITEM_COUNT_X_OFFSETS[item_name],
        )


def _draw_difference_counter(counter_ui, digit_sprite, found_count):
    center_x, center_y, width, height = DIFFERENCE_COUNTER_REGION
    counter_ui.draw(center_x, center_y, width, height)

    frame_width = digit_sprite.w // DIFFERENCE_COUNTER_DIGIT_COLUMNS
    digit_index = min(max(found_count, 0), len(CLICK_REGIONS))
    digit_center_x, digit_center_y = DIFFERENCE_COUNTER_DIGIT_CENTER
    digit_width, digit_height = DIFFERENCE_COUNTER_DIGIT_SIZE
    digit_sprite.clip_draw(
        digit_index * frame_width,
        0,
        frame_width,
        digit_sprite.h,
        digit_center_x,
        digit_center_y,
        digit_width,
        digit_height,
    )


def _eligible_hint_targets(game_frame, marked_regions):
    eligible = [
        name
        for name in CLICK_REGIONS
        if name not in marked_regions
        and _click_target_is_revealed(game_frame, name)
    ]
    return sorted(
        eligible,
        key=lambda name: (
            ANIMATION_SCHEDULE[CLICK_REGION_REVEAL_FRAMES[name][0]][0],
            CLICK_REGION_REVEAL_FRAMES[name][1],
        ),
    )


def _draw_button(button, region):
    center_x, center_y, width, height = region
    button.draw(center_x, center_y, width, height)


def run():
    evidence_music.start()
    try:
        return _run_evidence_game()
    finally:
        evidence_music.stop()


def _run_evidence_game():
    global LAST_RESULT

    LAST_RESULT = None
    background_sprite = load_image(
        str(Path(__file__).with_name("different_game1_background_animation_sprite.png"))
    )
    if (
        background_sprite.w != CANVAS_WIDTH * BACKGROUND_FRAME_COUNT
        or background_sprite.h != CANVAS_HEIGHT
    ):
        raise RuntimeError(
            "Background animation sprite must contain six 800x600 frames"
        )
    timer_sprite = load_image(
        str(Path(__file__).with_name("timer_animation_sprite.png"))
    )
    prepare_timer_sprite(timer_sprite)
    painting_sprite = load_image(
        str(Path(__file__).with_name("액자_animation_sprite.png"))
    )
    if (
        painting_sprite.w % PAINTING_FRAME_COUNT
        or painting_sprite.h < PAINTING_SOURCE_TOP + PAINTING_SOURCE_HEIGHT
    ):
        raise RuntimeError("Painting sprite dimensions do not match its six-frame layout")
    _enable_alpha(painting_sprite, "painting sprite")
    toolbox_sprite = load_image(
        str(Path(__file__).with_name("공구함_animation_sprite.png"))
    )
    if (
        toolbox_sprite.w < TOOLBOX_FRAME_COUNT * TOOLBOX_FRAME_WIDTH
        or toolbox_sprite.h < TOOLBOX_SOURCE_TOP + TOOLBOX_SOURCE_HEIGHT
    ):
        raise RuntimeError(
            "Toolbox sprite dimensions do not match its six-frame layout"
        )
    _enable_alpha(toolbox_sprite, "toolbox sprite")
    screw_sprite = load_image(
        str(Path(__file__).with_name("나사_animation_sprite.png"))
    )
    if (
        screw_sprite.w < SCREW_FRAME_COUNT * SCREW_FRAME_WIDTH
        or screw_sprite.h < SCREW_SOURCE_TOP + SCREW_SOURCE_HEIGHT
    ):
        raise RuntimeError("Screw sprite dimensions do not match its six-frame layout")
    _enable_alpha(screw_sprite, "screw sprite")
    glove_sprite = load_image(
        str(Path(__file__).with_name("장갑_animation_sprite.png"))
    )
    if (
        glove_sprite.w < GLOVE_FRAME_COUNT * GLOVE_FRAME_WIDTH
        or glove_sprite.h < GLOVE_SOURCE_TOP + GLOVE_SOURCE_HEIGHT
    ):
        raise RuntimeError("Glove sprite dimensions do not match its five-frame layout")
    _enable_alpha(glove_sprite, "glove sprite")
    hint_icon = load_image(str(Path(__file__).with_name("item_hint.png")))
    timer_icon = load_image(str(Path(__file__).with_name("item_timer.png")))
    item_count_digits = load_image(
        str(Path(__file__).with_name("item_count_digits.png"))
    )
    pause_dim = load_image(str(Path(__file__).with_name("pause_dim.png")))
    pause_resume_button = load_image(
        str(Path(__file__).with_name("different_pause_resume_button.png"))
    )
    pause_restart_button = load_image(
        str(Path(__file__).with_name("different_pause_restart_button.png"))
    )
    difference_counter_ui = load_image(
        str(Path(__file__).with_name("difference_counter_ui.png"))
    )
    difference_counter_digits = load_image(
        str(Path(__file__).with_name("difference_counter_digits.png"))
    )
    for asset, label in (
        (hint_icon, "hint icon"),
        (timer_icon, "timer icon"),
        (item_count_digits, "item count digits"),
        (pause_dim, "pause overlay"),
        (pause_resume_button, "pause resume button"),
        (pause_restart_button, "pause restart button"),
        (difference_counter_ui, "difference counter UI"),
        (difference_counter_digits, "difference counter digits"),
    ):
        _enable_alpha(asset, label)
    item_regions = _timer_item_regions(hint_icon, timer_icon, timer_sprite)
    o_marker = load_image(str(Path(__file__).with_name("O_ui.png")))
    _enable_alpha(o_marker, "click marker")
    hint_marker = load_image(
        str(Path(__file__).with_name("hint_highlight.png"))
    )
    _enable_alpha(hint_marker, "hint highlight")
    evidence_end_button = load_image(
        str(Path(__file__).with_name("button_evidence_end.png"))
    )
    exit_button = load_image(str(Path(__file__).with_name("button_exit.png")))
    retry_button = load_image(str(Path(__file__).with_name("button_start.png")))
    for asset, label in (
        (evidence_end_button, "evidence collection end button"),
        (exit_button, "exit button"),
        (retry_button, "retry button"),
    ):
        _enable_alpha(asset, label)

    while True:
        marked_regions = set()
        game_frame = 0
        time_limit_frames = TIMER_DURATION_FRAMES
        item_counts = {"hint": ITEM_COUNT_START, "timer": ITEM_COUNT_START}
        hinted_region = None
        frame_accumulator = 0.0
        previous_frame_time = monotonic()
        completion_frame = None
        completion_button_shown = False
        paused = False

        while True:
            current_time = monotonic()
            if not paused:
                frame_accumulator += current_time - previous_frame_time
            previous_frame_time = current_time
            if not paused:
                while (
                    frame_accumulator >= FRAME_DURATION
                    and game_frame < time_limit_frames
                ):
                    game_frame += 1
                    frame_accumulator -= FRAME_DURATION

            retry_round = False
            for event in get_events():
                if event.type == SDL_QUIT:
                    return "exit"
                if (
                    event.type != SDL_MOUSEBUTTONDOWN
                    or event.button != SDL_BUTTON_LEFT
                ):
                    continue

                if paused:
                    if _contains_click(
                        PAUSE_RESUME_BUTTON_REGION, event.x, event.y
                    ):
                        evidence_music.resume()
                        paused = False
                        previous_frame_time = monotonic()
                    elif _contains_click(
                        PAUSE_RESTART_BUTTON_REGION, event.x, event.y
                    ):
                        return "different_start"
                    continue

                all_found = len(marked_regions) == len(CLICK_REGIONS)
                if all_found:
                    if completion_button_shown and _contains_click(
                        END_BUTTON_REGION, event.x, event.y
                    ):
                        LAST_RESULT = {
                            "success": True,
                            "remaining_seconds": max(
                                time_limit_frames - completion_frame, 0
                            ) / TIMER_FPS,
                            "found_regions": frozenset(marked_regions),
                        }
                        return "evidence_summary"
                    continue

                if game_frame >= time_limit_frames:
                    if _contains_click(
                        RETRY_BUTTON_REGION, event.x, event.y
                    ):
                        retry_round = True
                        break
                    if _contains_click(EXIT_BUTTON_REGION, event.x, event.y):
                        LAST_RESULT = {
                            "success": False,
                            "remaining_seconds": 0.0,
                            "found_regions": frozenset(marked_regions),
                        }
                        return "title_ui"
                    continue

                if _contains_click(PAUSE_BUTTON_REGION, event.x, event.y):
                    paused = True
                    evidence_music.pause()
                    previous_frame_time = monotonic()
                    continue

                if _contains_click(item_regions[1], event.x, event.y):
                    if item_counts["timer"] > 0:
                        time_limit_frames += ITEM_TIME_BONUS_FRAMES
                        item_counts["timer"] -= 1
                        item_use_sound.play()
                    continue

                if _contains_click(item_regions[0], event.x, event.y):
                    if item_counts["hint"] > 0 and hinted_region is None:
                        eligible_targets = _eligible_hint_targets(
                            game_frame, marked_regions
                        )
                        if eligible_targets:
                            hinted_region = eligible_targets[0]
                            item_counts["hint"] -= 1
                            item_use_sound.play()
                    continue

                matching_regions = [
                    (name, region)
                    for name, region in CLICK_REGIONS.items()
                    if name not in marked_regions
                    and _click_target_is_revealed(game_frame, name)
                    and _contains_click(region, event.x, event.y)
                ]
                if matching_regions:
                    name, _ = min(
                        matching_regions,
                        key=lambda item: item[1][2] * item[1][3],
                    )
                    marked_regions.add(name)
                    difference_found_sound.play()
                    if name == hinted_region:
                        hinted_region = None
                    if len(marked_regions) == len(CLICK_REGIONS):
                        completion_frame = game_frame

            if retry_round:
                break

            all_found = len(marked_regions) == len(CLICK_REGIONS)
            animation_frame = (
                completion_frame
                if completion_frame is not None
                else game_frame
            )
            remaining_seconds = max(
                time_limit_frames - animation_frame, 0
            ) / TIMER_FPS
            timed_out = not all_found and game_frame >= time_limit_frames

            clear_canvas()
            _draw_background(
                background_sprite,
                0 if timed_out else animation_frame,
            )
            if not timed_out:
                _draw_painting(painting_sprite, animation_frame)
                _draw_toolbox(toolbox_sprite, animation_frame)
                _draw_screws(screw_sprite, animation_frame)
                _draw_glove(glove_sprite, animation_frame)

            _draw_click_markers(o_marker, marked_regions)
            _draw_hint_marker(
                hint_marker,
                hinted_region,
                game_frame / TIMER_FPS,
            )
            _draw_timer(timer_sprite, remaining_seconds)
            _draw_timer_items(
                hint_icon,
                timer_icon,
                item_count_digits,
                item_regions,
                item_counts,
            )
            _draw_difference_counter(
                difference_counter_ui,
                difference_counter_digits,
                len(marked_regions),
            )
            if all_found:
                _draw_button(evidence_end_button, END_BUTTON_REGION)
            elif timed_out:
                _draw_button(retry_button, RETRY_BUTTON_REGION)
                _draw_button(exit_button, EXIT_BUTTON_REGION)
            if paused:
                pause_dim.draw(
                    CANVAS_WIDTH // 2,
                    CANVAS_HEIGHT // 2,
                    CANVAS_WIDTH,
                    CANVAS_HEIGHT,
                )
                _draw_button(
                    pause_resume_button,
                    PAUSE_RESUME_BUTTON_REGION,
                )
                _draw_button(
                    pause_restart_button,
                    PAUSE_RESTART_BUTTON_REGION,
                )
            update_canvas()
            if all_found:
                completion_button_shown = True
            delay(0.01)
