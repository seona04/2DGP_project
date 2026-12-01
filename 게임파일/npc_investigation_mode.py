from math import hypot, pi, sin
from pathlib import Path
from time import monotonic

import indoor_antique_shop_mode
import indoor_lucas_workshop_mode
import indoor_noah_home_mode
import building_door_sound
import investigation_music
import item_use_sound
from npc_dialogues import NPC_DIALOGUES
from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BUTTON_LEFT,
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    SDLK_ESCAPE,
    SDLK_a,
    SDLK_d,
    SDLK_s,
    SDLK_w,
    clear_canvas,
    delay,
    get_events,
    load_font,
    load_image,
    update_canvas,
)


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
INTRO_IMAGE_FILES = (
    "investigation_mode_intro.png",
    "investigation_ui_guide.png",
)
INVESTIGATION_END_IMAGE_FILE = "investigation_complete.png"
INVESTIGATION_FADE_SECONDS = 1.2

TOKEN_ITEM_REGION = (72, 562, 112, 56)
TOKEN_BUTTON_REGION = TOKEN_ITEM_REGION
TOKEN_ICON_CENTER = (55, 562)
TOKEN_COUNT_CENTER = (113, 562)
DIALOGUE_CHOICE_REGIONS = (
    (485, 92, 560, 36),
    (485, 49, 560, 36),
)
DIALOGUE_FINISH_REGION = (645, 49, 220, 36)

PLAYER_FRAME_COLUMNS = 4
PLAYER_FRAME_ROWS = 4
PLAYER_SPRITE_FILE = "player_detective_walk_animation_sprite.png"
PLAYER_DRAW_WIDTH = 64
PLAYER_DRAW_HEIGHT = 80
PLAYER_FOOT_OFFSET = 30
PLAYER_SPEED = 150.0
WALK_FRAME_DURATION = 0.12
MAX_FRAME_DELTA = 0.05

NPC_DRAW_WIDTH = 54
NPC_DRAW_HEIGHT = 84
NPC_FOOT_OFFSET = 28
NPC_INTERACTION_RADIUS = 108.0

# Source rectangles use Pico2D's bottom-left origin. The portraits themselves
# are transparent cutouts so the solid portrait panel remains visible behind
# every NPC.
DIALOGUE_PORTRAIT_CROPS = {
    0: (234, 50, 845, 1083),
    1: (267, 48, 770, 1093),
    2: (249, 40, 787, 1086),
    3: (236, 54, 823, 1081),
}
NPC_ANIMATION_FRAME_CROPS = {
    "edward": (
        (132, 76, 305, 575),
        (675, 76, 305, 575),
        (1218, 76, 305, 575),
        (1761, 76, 305, 575),
    ),
    "alice": (
        (125, 57, 310, 594),
        (668, 57, 310, 594),
        (1211, 57, 310, 594),
        (1754, 57, 310, 594),
    ),
    "lucas": (
        (134, 79, 298, 574),
        (677, 79, 298, 574),
        (1220, 79, 298, 574),
        (1763, 79, 298, 574),
    ),
    "noah": (
        (100, 75, 335, 590),
        (643, 75, 335, 590),
        (1186, 75, 335, 590),
        (1729, 75, 335, 590),
    ),
}
NPC_ACTION_FRAME_CROPS = {
    "shop_watch": (
        (134, 67, 294, 585),
        (677, 67, 294, 585),
        (1220, 67, 294, 585),
        (1763, 67, 294, 585),
    ),
    "dust_display": (
        (112, 54, 298, 612),
        (655, 54, 298, 612),
        (1198, 54, 298, 612),
        (1741, 54, 298, 612),
    ),
    "repair_watch": (
        (112, 71, 307, 581),
        (655, 71, 307, 581),
        (1198, 71, 307, 581),
        (1741, 71, 307, 581),
    ),
    "read_book": (
        (91, 39, 334, 633),
        (634, 39, 334, 633),
        (1177, 39, 334, 633),
        (1720, 39, 334, 633),
    ),
}

# One first conversation is available for each of the four suspects. The
# planning document defines one statement token as four extra conversations;
# the starting token count was not specified, so this prototype begins with one.
INITIAL_FIRST_QUESTION_OPPORTUNITIES = len(NPC_DIALOGUES)
INITIAL_INVESTIGATION_TOKEN_COUNT = 4
EXTRA_QUESTION_OPPORTUNITIES_PER_TOKEN = 4
STATUS_MESSAGE_SECONDS = 2.8

# Screen-space rectangles for the three building footprints in the map image.
BUILDING_BLOCKERS = (
    (0, 0, 290, 270),
    (348, 0, 532, 178),
    (550, 0, 800, 270),
)
INTERIOR_MODES = {
    indoor_antique_shop_mode.BUILDING["key"]: indoor_antique_shop_mode,
    indoor_noah_home_mode.BUILDING["key"]: indoor_noah_home_mode,
    indoor_lucas_workshop_mode.BUILDING["key"]: indoor_lucas_workshop_mode,
}
BUILDING_ENTRIES = tuple(
    mode.BUILDING
    for mode in (
        indoor_antique_shop_mode,
        indoor_noah_home_mode,
        indoor_lucas_workshop_mode,
    )
)

DOOR_INTERACTION_RADIUS_X = 42
DOOR_INTERACTION_RADIUS_Y = 32
INTERIOR_DOOR_X = 400
INTERIOR_DOOR_FEET_Y = 520
INTERIOR_DOOR_RADIUS_X = 48
INTERIOR_DOOR_MIN_FEET_Y = 485
INTERIOR_MIN_X = 38
INTERIOR_MAX_X = CANVAS_WIDTH - 38
INTERIOR_MIN_FEET_Y = 65
INTERIOR_MAX_FEET_Y = 535
PLAYER_MIN_X = 20
PLAYER_MAX_X = CANVAS_WIDTH - 20
PLAYER_MIN_FEET_Y = 72
PLAYER_MAX_FEET_Y = 570


def _contains_click(region, mouse_x, mouse_y):
    center_x, center_y, width, height = region
    left = center_x - width / 2
    right = center_x + width / 2
    top = CANVAS_HEIGHT - center_y - height / 2
    bottom = CANVAS_HEIGHT - center_y + height / 2
    return left <= mouse_x < right and top <= mouse_y < bottom


def _can_stand_at(x, feet_y):
    if not (
        PLAYER_MIN_X <= x <= PLAYER_MAX_X
        and PLAYER_MIN_FEET_Y <= feet_y <= PLAYER_MAX_FEET_Y
    ):
        return False

    for left, top, right, bottom in BUILDING_BLOCKERS:
        if left <= x <= right and top <= feet_y <= bottom:
            return False
    return True


def _find_building_door(x, feet_y):
    for building in BUILDING_ENTRIES:
        if (
            abs(x - building["door_x"]) <= DOOR_INTERACTION_RADIUS_X
            and abs(feet_y - building["door_y"]) <= DOOR_INTERACTION_RADIUS_Y
        ):
            return building
    return None


def _can_stand_inside(building, x, feet_y):
    if not (
        INTERIOR_MIN_X <= x <= INTERIOR_MAX_X
        and INTERIOR_MIN_FEET_Y <= feet_y <= INTERIOR_MAX_FEET_Y
    ):
        return False

    for left, top, right, bottom in building["obstacles"]:
        if left <= x <= right and top <= feet_y <= bottom:
            return False
    return True


def _near_interior_door(x, feet_y):
    return (
        abs(x - INTERIOR_DOOR_X) <= INTERIOR_DOOR_RADIUS_X
        and feet_y >= INTERIOR_DOOR_MIN_FEET_Y
    )


def _draw_player(sprite, direction_row, frame_column, x, feet_y):
    # Divide the sheet by proportional boundaries so odd-sized sheets still
    # keep their outermost pixel in the final row and column.
    frame_left = frame_column * sprite.w // PLAYER_FRAME_COLUMNS
    frame_right = (frame_column + 1) * sprite.w // PLAYER_FRAME_COLUMNS
    frame_bottom = (
        sprite.h - (direction_row + 1) * sprite.h // PLAYER_FRAME_ROWS
    )
    frame_top = sprite.h - direction_row * sprite.h // PLAYER_FRAME_ROWS
    frame_width = frame_right - frame_left
    frame_height = frame_top - frame_bottom
    draw_center_y = CANVAS_HEIGHT - feet_y + PLAYER_FOOT_OFFSET

    sprite.clip_draw(
        frame_left,
        frame_bottom,
        frame_width,
        frame_height,
        x,
        draw_center_y,
        PLAYER_DRAW_WIDTH,
        PLAYER_DRAW_HEIGHT,
    )


def _npc_render_feet_y(location, dialogue):
    if dialogue and dialogue["npc_id"] == location["id"]:
        return location.get("talk_feet_y", location["feet_y"])
    return location["feet_y"]


def _draw_npc(
    npc_sprites,
    action_sprites,
    location,
    talking,
    animation_time,
):
    npc_id = location["id"]
    if talking:
        frame_index = 2 + int(animation_time / 0.45) % 2
        sprite = npc_sprites[npc_id]
        frame_left, frame_bottom, frame_width, frame_height = (
            NPC_ANIMATION_FRAME_CROPS[npc_id][frame_index]
        )
        feet_y = location.get("talk_feet_y", location["feet_y"])
    elif location.get("action") in action_sprites:
        action = location["action"]
        frame_index = int(animation_time / 0.36) % 4
        sprite = action_sprites[action]
        frame_left, frame_bottom, frame_width, frame_height = (
            NPC_ACTION_FRAME_CROPS[action][frame_index]
        )
        feet_y = location["feet_y"]
    else:
        frame_index = int(animation_time / 0.45) % 2
        sprite = npc_sprites[npc_id]
        frame_left, frame_bottom, frame_width, frame_height = (
            NPC_ANIMATION_FRAME_CROPS[npc_id][frame_index]
        )
        feet_y = location["feet_y"]

    draw_center_y = CANVAS_HEIGHT - feet_y + NPC_FOOT_OFFSET
    sprite.clip_draw(
        frame_left,
        frame_bottom,
        frame_width,
        frame_height,
        location["x"],
        draw_center_y,
        NPC_DRAW_WIDTH,
        NPC_DRAW_HEIGHT,
    )


def _find_clicked_npc(building, mouse_x, mouse_y):
    for location in building["npcs"]:
        npc = NPC_DIALOGUES[location["id"]]
        left = location["x"] - NPC_DRAW_WIDTH / 2
        right = location["x"] + NPC_DRAW_WIDTH / 2
        top = location["feet_y"] - 72
        bottom = location["feet_y"] + 12
        if left <= mouse_x < right and top <= mouse_y < bottom:
            return location, npc
    return None, None


def _wrap_text(text, max_characters=34):
    lines = []
    for paragraph in text.splitlines() or [text]:
        remaining = paragraph.strip()
        if not remaining:
            lines.append("")
            continue
        while len(remaining) > max_characters:
            split_at = remaining.rfind(" ", 0, max_characters + 1)
            if split_at <= 0:
                split_at = max_characters
            lines.append(remaining[:split_at].strip())
            remaining = remaining[split_at:].strip()
        lines.append(remaining)
    return lines


def _draw_font_line(font, x, y, text, color=(255, 235, 191)):
    try:
        font.draw(x + 1, y - 1, text, (18, 13, 22))
        font.draw(x, y, text, color)
    except TypeError:
        font.draw(x, y, text)


def _draw_centered_font_line(font, center_x, y, text, font_size, color):
    text_width = sum(
        font_size * (0.55 if character.isspace() else 1)
        for character in text
    )
    _draw_font_line(font, center_x - text_width / 2, y, text, color)


def _new_investigation_state(initial_token_count=INITIAL_INVESTIGATION_TOKEN_COUNT):
    return {
        "token_count": max(0, int(initial_token_count)),
        "token_armed": False,
        "first_questions": INITIAL_FIRST_QUESTION_OPPORTUNITIES,
        "extra_questions": 0,
        "progress": {
            npc_id: {"visited": False, "asked": set()}
            for npc_id in NPC_DIALOGUES
        },
    }


def _available_questions(npc, progress):
    return [
        (index, question)
        for index, question in enumerate(npc["questions"])
        if index not in progress["asked"]
    ]


def _has_available_npc_dialogue(state):
    for npc_id, npc in NPC_DIALOGUES.items():
        progress = state["progress"][npc_id]
        if not _available_questions(npc, progress):
            continue
        if progress["visited"] and state["extra_questions"] > 0:
            return True
        if not progress["visited"] and state["first_questions"] > 0:
            return True
    return False


def _investigation_is_complete(state, dialogue):
    return (
        state["token_count"] <= 0
        and dialogue is None
        and not _has_available_npc_dialogue(state)
    )


def _open_npc_dialogue(npc_id, state):
    npc = NPC_DIALOGUES[npc_id]
    progress = state["progress"][npc_id]
    remaining_questions = _available_questions(npc, progress)
    if not remaining_questions:
        return None, f"{npc['name']}에게 더 물어볼 내용은 없습니다."

    if not progress["visited"]:
        if state["first_questions"] <= 0:
            if state["token_armed"] and state["token_count"] > 0:
                state["token_count"] -= 1
                item_use_sound.play()
                state["extra_questions"] += EXTRA_QUESTION_OPPORTUNITIES_PER_TOKEN
                state["extra_questions"] -= 1
                source = "extra"
            else:
                return None, "첫 대화 기회가 부족합니다. 수사 토큰을 준비하세요."
        else:
            state["first_questions"] -= 1
            source = "first"

        if state["token_armed"]:
            state["token_armed"] = False
        return {
            "npc_id": npc_id,
            "phase": "greeting",
            "source": source,
            "text": npc["greeting"],
        }, None

    if state["token_armed"]:
        if state["token_count"] <= 0:
            state["token_armed"] = False
            return None, "사용할 수사 토큰이 없습니다."
        state["token_count"] -= 1
        item_use_sound.play()
        state["extra_questions"] += EXTRA_QUESTION_OPPORTUNITIES_PER_TOKEN
        state["token_armed"] = False

    if state["extra_questions"] <= 0:
        if state["token_count"] > 0:
            return None, "다른 질문을 하려면 먼저 수사 토큰을 클릭하세요."
        return None, "남은 질문 기회가 없습니다."

    state["extra_questions"] -= 1
    return {
        "npc_id": npc_id,
        "phase": "questions",
        "source": "extra",
        "text": "다시 질문할 수 있습니다. 무엇을 더 확인하고 싶으신가요?",
    }, None


def _refund_unanswered_dialogue(dialogue, state):
    if dialogue["source"] == "first":
        state["first_questions"] += 1
    else:
        state["extra_questions"] += 1


def _dialogue_choices(dialogue, state):
    npc = NPC_DIALOGUES[dialogue["npc_id"]]
    progress = state["progress"][dialogue["npc_id"]]

    if dialogue["phase"] == "answer":
        return []
    if dialogue["phase"] == "greeting":
        return [
            ("계속해서 이야기를 듣는다", "continue"),
            ("대화를 취소한다", "cancel"),
        ]
    if dialogue["phase"] in ("intro", "questions"):
        choices = [
            (question["label"], ("question", index))
            for index, question in _available_questions(npc, progress)
        ]
        while len(choices) < 2:
            choices.append(("대화를 마친다", "cancel"))
        return choices[:2]
    return []


def _draw_dialogue(
    dialogue_ui,
    finish_dialogue_ui,
    portrait_background,
    dialogue_portraits,
    font,
    small_font,
    dialogue,
    state,
):
    npc = NPC_DIALOGUES[dialogue["npc_id"]]
    portrait_background.draw(102, 250, 157, 202)
    active_dialogue_ui = (
        finish_dialogue_ui
        if dialogue["phase"] == "answer"
        else dialogue_ui
    )
    active_dialogue_ui.draw(
        CANVAS_WIDTH // 2,
        CANVAS_HEIGHT // 2,
        CANVAS_WIDTH,
        CANVAS_HEIGHT,
    )

    portrait_left, portrait_bottom, portrait_width, portrait_height = (
        DIALOGUE_PORTRAIT_CROPS[npc["sheet_row"]]
    )
    dialogue_portraits[npc["sheet_row"]].clip_draw(
        portrait_left,
        portrait_bottom,
        portrait_width,
        portrait_height,
        102,
        250,
        145,
        190,
    )
    _draw_centered_font_line(
        font, 103, 132, npc["name"], 17, (255, 225, 156)
    )
    _draw_centered_font_line(
        small_font, 103, 119, npc["role"], 12, (240, 220, 191)
    )

    for line_number, line in enumerate(
        _wrap_text(dialogue["text"], max_characters=30)[:4]
    ):
        _draw_font_line(font, 205, 187 - line_number * 22, line)

    if dialogue["phase"] == "answer":
        _draw_centered_font_line(
            font,
            DIALOGUE_FINISH_REGION[0],
            43,
            "클릭하여 대화 마치기",
            17,
            (255, 238, 204),
        )
    else:
        choices = _dialogue_choices(dialogue, state)
        for index, (label, _action) in enumerate(choices):
            _draw_font_line(
                font,
                210,
                86 - index * 42,
                f"{index + 1}. {label}",
                (255, 238, 204),
            )


def _draw_investigation_hud(
    font, token_icon, count_digits, state, status_message
):
    token_icon.clip_draw(
        333,
        222,
        863,
        487,
        TOKEN_ICON_CENTER[0],
        TOKEN_ICON_CENTER[1],
        76,
        43,
    )
    count = state["token_count"]
    if count <= 2:
        frame_width = count_digits.w // 3
        count_digits.clip_draw(
            max(count, 0) * frame_width,
            0,
            frame_width,
            count_digits.h,
            TOKEN_COUNT_CENTER[0],
            TOKEN_COUNT_CENTER[1],
            14,
            17,
        )
    else:
        _draw_centered_font_line(
            font,
            TOKEN_COUNT_CENTER[0],
            554,
            str(count),
            17,
            (255, 229, 174),
        )
    if status_message:
        _draw_font_line(font, 220, 500, status_message, (255, 232, 172))


def _choose_dialogue_option(dialogue, state, choice_index):
    choices = _dialogue_choices(dialogue, state)
    if not 0 <= choice_index < len(choices):
        return dialogue, None

    _label, action = choices[choice_index]
    if action == "continue":
        npc = NPC_DIALOGUES[dialogue["npc_id"]]
        dialogue["phase"] = "intro"
        dialogue["text"] = npc["opening"]
        return dialogue, None
    if action == "cancel":
        _refund_unanswered_dialogue(dialogue, state)
        return None, "대화를 마쳤습니다."
    if action == "close":
        return None, None

    action_type, question_index = action
    if action_type == "question":
        npc = NPC_DIALOGUES[dialogue["npc_id"]]
        state["progress"][dialogue["npc_id"]]["visited"] = True
        state["progress"][dialogue["npc_id"]]["asked"].add(question_index)
        dialogue["phase"] = "answer"
        dialogue["text"] = npc["questions"][question_index]["answer"]
    return dialogue, None


def _load_korean_font(size=17):
    candidates = (
        Path(__file__).with_name("malgun.ttf"),
        Path("C:/Windows/Fonts/malgun.ttf"),
        Path("C:/Windows/Fonts/NanumGothic.ttf"),
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return load_font(str(candidate), size)
    raise FileNotFoundError(
        "한국어 대사 표시용 글꼴을 찾지 못했습니다. "
        "Windows에서는 맑은 고딕(malgun.ttf)을 설치해 주세요."
    )


def _draw_click_prompt(font, elapsed):
    pulse = (sin(elapsed * 2 * pi / 1.1) + 1) / 2
    text = "click!"
    x = CANVAS_WIDTH - 94
    y = 18
    color = (255, int(175 + 80 * pulse), int(80 + 150 * pulse))
    font.draw(x - 1, y, text, (int(115 + 100 * pulse), 62, 34))
    font.draw(x + 2, y - 2, text, (24, 15, 24))
    font.draw(x, y, text, color)


def _show_investigation_intros():
    asset_dir = Path(__file__).resolve().parent
    intro_images = [
        load_image(str(asset_dir / image_name))
        for image_name in INTRO_IMAGE_FILES
    ]
    click_font = _load_korean_font(20)

    for image in intro_images:
        scene_started = monotonic()
        while True:
            advance = False
            for event in get_events():
                if event.type == SDL_QUIT:
                    return "exit"
                if (
                    event.type == SDL_MOUSEBUTTONDOWN
                    and event.button == SDL_BUTTON_LEFT
                ):
                    advance = True
                    break

            if advance:
                break

            clear_canvas()
            image.draw(
                CANVAS_WIDTH // 2,
                CANVAS_HEIGHT // 2,
                CANVAS_WIDTH,
                CANVAS_HEIGHT,
            )
            _draw_click_prompt(click_font, monotonic() - scene_started)
            update_canvas()
            delay(0.01)

    return "continue"


def _show_investigation_ending(
    ending_image,
    title_font,
    font,
    small_font,
):
    scene_started = monotonic()
    while True:
        elapsed = monotonic() - scene_started
        opacity = min(elapsed / INVESTIGATION_FADE_SECONDS, 1.0)
        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if (
                opacity >= 1.0
                and event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
            ):
                return "suspect_arrest"

        clear_canvas()
        ending_image.opacify(opacity)
        ending_image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        ending_image.opacify(1.0)

        title_color = tuple(
            int(channel * opacity) for channel in (255, 225, 156)
        )
        body_color = tuple(
            int(channel * opacity) for channel in (244, 224, 190)
        )
        _draw_centered_font_line(
            title_font,
            CANVAS_WIDTH // 2,
            445,
            "수사 모드를 마칩니다...",
            28,
            title_color,
        )
        _draw_centered_font_line(
            font,
            CANVAS_WIDTH // 2,
            402,
            "수사 토큰을 모두 사용했습니다.",
            17,
            body_color,
        )
        if opacity >= 1.0:
            pulse = (sin(elapsed * 2 * pi / 1.1) + 1) / 2
            prompt_color = (
                int(255 * (0.72 + 0.28 * pulse)),
                int(210 * (0.72 + 0.28 * pulse)),
                int(135 * (0.72 + 0.28 * pulse)),
            )
            _draw_centered_font_line(
                small_font,
                CANVAS_WIDTH // 2,
                34,
                "클릭하여 범인 검거 모드로 이동",
                12,
                prompt_color,
            )
        update_canvas()
        delay(0.01)


def _run_interior(
    building,
    room_image,
    player_sprite,
    npc_sprites,
    action_sprites,
    dialogue_ui,
    finish_dialogue_ui,
    portrait_background,
    dialogue_portraits,
    token_icon,
    count_digits,
    font,
    small_font,
    ending_image,
    fade_overlay,
    title_font,
    state,
):
    pressed_keys = set()
    player_x = INTERIOR_DOOR_X
    player_feet_y = INTERIOR_DOOR_FEET_Y
    direction_row = 3
    walk_elapsed = 0.0
    previous_time = monotonic()
    dialogue = None
    status_message = None
    status_until = 0.0
    ending_started = None

    while True:
        current_time = monotonic()
        delta_time = min(current_time - previous_time, MAX_FRAME_DELTA)
        previous_time = current_time
        if _investigation_is_complete(state, dialogue):
            if ending_started is None:
                ending_started = current_time
                pressed_keys.clear()
        if current_time >= status_until:
            status_message = None

        for event in get_events():
            if ending_started is not None:
                if event.type == SDL_QUIT:
                    return "exit"
                continue
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    if dialogue is not None:
                        if dialogue["phase"] != "answer":
                            _refund_unanswered_dialogue(dialogue, state)
                        dialogue = None
                    else:
                        return "outside"
                    pressed_keys.clear()
                elif dialogue is None:
                    pressed_keys.add(event.key)
            elif event.type == SDL_KEYUP:
                pressed_keys.discard(event.key)
            elif (
                event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
            ):
                if dialogue is not None:
                    if dialogue["phase"] == "answer":
                        if _contains_click(
                            DIALOGUE_FINISH_REGION, event.x, event.y
                        ):
                            dialogue = None
                    else:
                        for choice_index, region in enumerate(
                            DIALOGUE_CHOICE_REGIONS
                        ):
                            if _contains_click(region, event.x, event.y):
                                dialogue, message = _choose_dialogue_option(
                                    dialogue, state, choice_index
                                )
                                if message:
                                    status_message = message
                                    status_until = monotonic() + STATUS_MESSAGE_SECONDS
                                pressed_keys.clear()
                                break
                    continue

                if _contains_click(TOKEN_BUTTON_REGION, event.x, event.y):
                    if state["token_count"] <= 0:
                        status_message = "보유한 수사 토큰이 없습니다."
                    else:
                        state["token_armed"] = not state["token_armed"]
                        status_message = (
                            "재질문할 NPC를 클릭하세요."
                            if state["token_armed"]
                            else "수사 토큰 사용 준비를 취소했습니다."
                        )
                    status_until = monotonic() + STATUS_MESSAGE_SECONDS
                    continue

                location, npc = _find_clicked_npc(
                    building, event.x, event.y
                )
                if location is not None:
                    distance = hypot(
                        player_x - location["x"],
                        player_feet_y - location["feet_y"],
                    )
                    if distance > NPC_INTERACTION_RADIUS:
                        status_message = "NPC 앞으로 가까이 이동하세요."
                        status_until = monotonic() + STATUS_MESSAGE_SECONDS
                        continue
                    dialogue, message = _open_npc_dialogue(
                        location["id"], state
                    )
                    if message:
                        status_message = message
                        status_until = monotonic() + STATUS_MESSAGE_SECONDS
                    pressed_keys.clear()

        if _investigation_is_complete(state, dialogue):
            if ending_started is None:
                ending_started = monotonic()
                pressed_keys.clear()

        if ending_started is not None:
            frame_column = 0
        elif dialogue is None:
            if SDLK_s in pressed_keys and _near_interior_door(
                player_x, player_feet_y
            ):
                return "outside"

            move_x = int(SDLK_d in pressed_keys) - int(SDLK_a in pressed_keys)
            move_y = int(SDLK_s in pressed_keys) - int(SDLK_w in pressed_keys)
            moving = move_x != 0 or move_y != 0

            if moving:
                if abs(move_x) >= abs(move_y):
                    direction_row = 2 if move_x > 0 else 1
                else:
                    direction_row = 0 if move_y > 0 else 3

                previous_x = player_x
                previous_feet_y = player_feet_y
                length = (move_x * move_x + move_y * move_y) ** 0.5
                step_x = move_x / length * PLAYER_SPEED * delta_time
                step_y = move_y / length * PLAYER_SPEED * delta_time

                next_x = player_x + step_x
                if _can_stand_inside(building, next_x, player_feet_y):
                    player_x = next_x

                next_feet_y = player_feet_y + step_y
                if _can_stand_inside(building, player_x, next_feet_y):
                    player_feet_y = next_feet_y

                moved = player_x != previous_x or player_feet_y != previous_feet_y
                if moved:
                    walk_elapsed += delta_time
                    frame_column = int(walk_elapsed / WALK_FRAME_DURATION) % 4
                else:
                    walk_elapsed = 0.0
                    frame_column = 0
            else:
                walk_elapsed = 0.0
                frame_column = 0
        else:
            frame_column = 0

        clear_canvas()
        room_image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )

        room_npcs = [
            (location, NPC_DIALOGUES[location["id"]])
            for location in building["npcs"]
        ]
        for location, npc in sorted(
            room_npcs,
            key=lambda entry: _npc_render_feet_y(entry[0], dialogue),
        ):
            if _npc_render_feet_y(location, dialogue) <= player_feet_y:
                _draw_npc(
                    npc_sprites,
                    action_sprites,
                    location,
                    dialogue is not None
                    and dialogue["npc_id"] == location["id"],
                    current_time,
                )
        _draw_player(
            player_sprite,
            direction_row,
            frame_column,
            player_x,
            player_feet_y,
        )
        for location, npc in sorted(
            room_npcs,
            key=lambda entry: _npc_render_feet_y(entry[0], dialogue),
        ):
            if _npc_render_feet_y(location, dialogue) > player_feet_y:
                _draw_npc(
                    npc_sprites,
                    action_sprites,
                    location,
                    dialogue is not None
                    and dialogue["npc_id"] == location["id"],
                    current_time,
                )

        _draw_investigation_hud(
            font, token_icon, count_digits, state, status_message
        )
        if dialogue is not None:
            _draw_dialogue(
                dialogue_ui,
                finish_dialogue_ui,
                portrait_background,
                dialogue_portraits,
                font,
                small_font,
                dialogue,
                state,
            )
        fade_progress = 0.0
        if ending_started is not None:
            fade_progress = min(
                (monotonic() - ending_started) / INVESTIGATION_FADE_SECONDS,
                1.0,
            )
            fade_overlay.opacify(fade_progress)
            for _ in range(6):
                fade_overlay.draw(
                    CANVAS_WIDTH // 2,
                    CANVAS_HEIGHT // 2,
                    CANVAS_WIDTH,
                    CANVAS_HEIGHT,
                )
            fade_overlay.opacify(1.0)
        update_canvas()
        if fade_progress >= 1.0:
            return _show_investigation_ending(
                ending_image,
                title_font,
                font,
                small_font,
            )
        delay(0.01)


def _load_assets():
    asset_dir = Path(__file__).resolve().parent
    map_image = load_image(str(asset_dir / "npc_investigation_map.png"))
    player_sprite = load_image(
        str(asset_dir / PLAYER_SPRITE_FILE)
    )
    npc_sprites = {
        npc_id: load_image(
            str(asset_dir / f"{npc_id}_investigation_sprite.png")
        )
        for npc_id in NPC_DIALOGUES
    }
    action_sprites = {
        "shop_watch": load_image(
            str(asset_dir / "edward_shop_action_sprite.png")
        ),
        "dust_display": load_image(
            str(asset_dir / "alice_dusting_action_sprite.png")
        ),
        "repair_watch": load_image(
            str(asset_dir / "lucas_repair_action_sprite.png")
        ),
        "read_book": load_image(
            str(asset_dir / "noah_reading_action_sprite.png")
        ),
    }
    dialogue_ui = load_image(str(asset_dir / "investigation_dialogue_ui.png"))
    finish_dialogue_ui = load_image(
        str(asset_dir / "investigation_dialogue_finish_ui.png")
    )
    portrait_background = load_image(
        str(asset_dir / "portrait_background.png")
    )
    dialogue_portraits = {
        0: load_image(str(asset_dir / "edward_dialogue_portrait.png")),
        1: load_image(str(asset_dir / "alice_dialogue_portrait.png")),
        2: load_image(str(asset_dir / "lucas_dialogue_portrait.png")),
        3: load_image(str(asset_dir / "noah_dialogue_portrait.png")),
    }
    token_icon = load_image(str(asset_dir / "investigation_token.png"))
    count_digits = load_image(str(asset_dir / "item_count_digits.png"))
    ending_image = load_image(
        str(asset_dir / INVESTIGATION_END_IMAGE_FILE)
    )
    fade_overlay = load_image(str(asset_dir / "pause_dim.png"))
    font = _load_korean_font(17)
    small_font = _load_korean_font(12)
    title_font = _load_korean_font(28)

    if (
        player_sprite.w < PLAYER_FRAME_COLUMNS
        or player_sprite.h < PLAYER_FRAME_ROWS
    ):
        raise RuntimeError("Player walking sprite must use a 4x4 frame grid")
    for image, label in (
        (player_sprite, "player walking sprite"),
        (dialogue_ui, "dialogue UI"),
        (finish_dialogue_ui, "dialogue finish UI"),
        (portrait_background, "portrait background"),
        (token_icon, "investigation token"),
        (count_digits, "item count digits"),
        (ending_image, "investigation ending image"),
        (fade_overlay, "investigation fade overlay"),
    ):
        result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
        if result != 0:
            raise RuntimeError(
                f"Could not enable alpha blending for {label}: SDL error {result}"
            )
    for npc_id, npc_sprite in npc_sprites.items():
        result = SDL_SetTextureBlendMode(npc_sprite.texture, SDL_BLENDMODE_BLEND)
        if result != 0:
            raise RuntimeError(
                f"Could not enable alpha blending for {npc_id} sprite: "
                f"SDL error {result}"
            )
    for action, action_sprite in action_sprites.items():
        result = SDL_SetTextureBlendMode(
            action_sprite.texture, SDL_BLENDMODE_BLEND
        )
        if result != 0:
            raise RuntimeError(
                f"Could not enable alpha blending for {action} action: "
                f"SDL error {result}"
            )
    for row, portrait in dialogue_portraits.items():
        result = SDL_SetTextureBlendMode(portrait.texture, SDL_BLENDMODE_BLEND)
        if result != 0:
            raise RuntimeError(
                f"Could not enable alpha blending for dialogue portrait {row}: "
                f"SDL error {result}"
            )
    return (
        map_image,
        player_sprite,
        npc_sprites,
        action_sprites,
        dialogue_ui,
        finish_dialogue_ui,
        portrait_background,
        dialogue_portraits,
        token_icon,
        count_digits,
        font,
        small_font,
        ending_image,
        fade_overlay,
        title_font,
    )


def run(initial_token_count=INITIAL_INVESTIGATION_TOKEN_COUNT):
    investigation_music.start()
    try:
        return _run_investigation(initial_token_count)
    finally:
        investigation_music.stop()


def _run_investigation(initial_token_count):
    intro_result = _show_investigation_intros()
    if intro_result == "exit":
        return "exit"

    (
        map_image,
        player_sprite,
        npc_sprites,
        action_sprites,
        dialogue_ui,
        finish_dialogue_ui,
        portrait_background,
        dialogue_portraits,
        token_icon,
        count_digits,
        font,
        small_font,
        ending_image,
        fade_overlay,
        title_font,
    ) = _load_assets()
    state = _new_investigation_state(initial_token_count)

    pressed_keys = set()
    player_x = CANVAS_WIDTH / 2
    player_feet_y = 540
    direction_row = 0
    walk_elapsed = 0.0
    previous_time = monotonic()

    while True:
        current_time = monotonic()
        delta_time = min(current_time - previous_time, MAX_FRAME_DELTA)
        previous_time = current_time

        for event in get_events():
            if event.type == SDL_QUIT:
                return "exit"
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    return "title_ui"
                pressed_keys.add(event.key)
            elif event.type == SDL_KEYUP:
                pressed_keys.discard(event.key)
            elif (
                event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
            ):
                if _contains_click(TOKEN_BUTTON_REGION, event.x, event.y):
                    if state["token_count"] > 0:
                        state["token_armed"] = not state["token_armed"]

        building = (
            _find_building_door(player_x, player_feet_y)
            if SDLK_w in pressed_keys
            else None
        )
        if building is not None:
            outside_position = (player_x, player_feet_y)
            pressed_keys.clear()
            building_door_sound.play()
            interior_mode = INTERIOR_MODES[building["key"]]
            result = interior_mode.run(
                _run_interior,
                player_sprite,
                npc_sprites,
                action_sprites,
                dialogue_ui,
                finish_dialogue_ui,
                portrait_background,
                dialogue_portraits,
                token_icon,
                count_digits,
                font,
                small_font,
                ending_image,
                fade_overlay,
                title_font,
                state,
            )
            if result != "outside":
                return result

            building_door_sound.play()
            player_x, player_feet_y = outside_position
            direction_row = 0
            walk_elapsed = 0.0
            previous_time = monotonic()
            continue

        move_x = int(SDLK_d in pressed_keys) - int(SDLK_a in pressed_keys)
        move_y = int(SDLK_s in pressed_keys) - int(SDLK_w in pressed_keys)
        moving = move_x != 0 or move_y != 0

        if moving:
            if abs(move_x) >= abs(move_y):
                direction_row = 2 if move_x > 0 else 1
            else:
                direction_row = 0 if move_y > 0 else 3

            previous_x = player_x
            previous_feet_y = player_feet_y
            length = (move_x * move_x + move_y * move_y) ** 0.5
            step_x = move_x / length * PLAYER_SPEED * delta_time
            step_y = move_y / length * PLAYER_SPEED * delta_time

            next_x = player_x + step_x
            if _can_stand_at(next_x, player_feet_y):
                player_x = next_x

            next_feet_y = player_feet_y + step_y
            if _can_stand_at(player_x, next_feet_y):
                player_feet_y = next_feet_y

            moved = player_x != previous_x or player_feet_y != previous_feet_y
            if moved:
                walk_elapsed += delta_time
                frame_column = int(walk_elapsed / WALK_FRAME_DURATION) % 4
            else:
                walk_elapsed = 0.0
                frame_column = 0
        else:
            walk_elapsed = 0.0
            frame_column = 0

        clear_canvas()
        map_image.draw(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            CANVAS_WIDTH,
            CANVAS_HEIGHT,
        )
        _draw_player(
            player_sprite,
            direction_row,
            frame_column,
            player_x,
            player_feet_y,
        )
        _draw_investigation_hud(
            font, token_icon, count_digits, state, None
        )
        update_canvas()
        delay(0.01)
