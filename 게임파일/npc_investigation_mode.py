from pathlib import Path
from time import monotonic

from pico2d import (
    SDL_BLENDMODE_BLEND,
    SDL_BUTTON_LEFT,
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDL_MOUSEBUTTONDOWN,
    SDL_QUIT,
    SDL_SetTextureBlendMode,
    SDLK_DOWN,
    SDLK_ESCAPE,
    SDLK_LEFT,
    SDLK_RIGHT,
    SDLK_UP,
    clear_canvas,
    delay,
    get_events,
    load_image,
    update_canvas,
)


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600

EXIT_BUTTON_REGION = (700, 55, 160, 34)

PLAYER_FRAME_COLUMNS = 4
PLAYER_FRAME_ROWS = 4
PLAYER_DRAW_WIDTH = 64
PLAYER_DRAW_HEIGHT = 80
# The character's feet sit about 30 pixels below the center of the drawn cell.
PLAYER_FOOT_OFFSET = 30
PLAYER_SPEED = 150.0
WALK_FRAME_DURATION = 0.12
MAX_FRAME_DELTA = 0.05

# Screen-space rectangles for the three building footprints in the map image.
# The roads in front of their doors remain walkable so the player can approach.
BUILDING_BLOCKERS = (
    (0, 0, 290, 270),
    (348, 0, 532, 178),
    (550, 0, 800, 270),
)
BUILDING_ENTRIES = (
    {
        "key": "antique_shop",
        "image": "indoor_antique_shop.png",
        "door_x": 158,
        "door_y": 286,
        "obstacles": (
            (45, 55, 230, 238),
            (455, 55, 755, 305),
            (125, 405, 300, 505),
            (505, 405, 700, 505),
        ),
    },
    {
        "key": "noah_home",
        "image": "indoor_noah_home.png",
        "door_x": 435,
        "door_y": 192,
        "obstacles": (
            (45, 55, 215, 345),
            (325, 55, 480, 235),
            (515, 55, 755, 275),
            (480, 325, 700, 465),
            (45, 375, 225, 505),
            (710, 430, 760, 520),
        ),
    },
    {
        "key": "lucas_workshop",
        "image": "indoor_lucas_workshop.png",
        "door_x": 668,
        "door_y": 286,
        "obstacles": (
            (45, 55, 200, 270),
            (205, 55, 740, 205),
            (210, 205, 690, 355),
            (45, 325, 190, 505),
            (605, 325, 755, 510),
        ),
    },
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
            and abs(feet_y - building["door_y"])
            <= DOOR_INTERACTION_RADIUS_Y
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
    frame_width = sprite.w // PLAYER_FRAME_COLUMNS
    frame_height = sprite.h // PLAYER_FRAME_ROWS
    frame_left = frame_column * frame_width
    row_from_top = direction_row
    frame_bottom = sprite.h - (row_from_top + 1) * frame_height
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


def _run_interior(building, room_image, player_sprite, exit_button):
    pressed_keys = set()
    player_x = INTERIOR_DOOR_X
    player_feet_y = INTERIOR_DOOR_FEET_Y
    direction_row = 3  # Face into the room after entering through the door.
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
                    return "outside"
                pressed_keys.add(event.key)
            elif event.type == SDL_KEYUP:
                pressed_keys.discard(event.key)
            elif (
                event.type == SDL_MOUSEBUTTONDOWN
                and event.button == SDL_BUTTON_LEFT
                and _contains_click(EXIT_BUTTON_REGION, event.x, event.y)
            ):
                return "title_ui"

        if SDLK_DOWN in pressed_keys and _near_interior_door(
            player_x, player_feet_y
        ):
            return "outside"

        move_x = int(SDLK_RIGHT in pressed_keys) - int(
            SDLK_LEFT in pressed_keys
        )
        move_y = int(SDLK_DOWN in pressed_keys) - int(
            SDLK_UP in pressed_keys
        )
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

        clear_canvas()
        room_image.draw(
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
        center_x, center_y, width, height = EXIT_BUTTON_REGION
        exit_button.draw(center_x, center_y, width, height)
        update_canvas()
        delay(0.01)


def run():
    map_image = load_image(
        str(Path(__file__).with_name("npc_investigation_map.png"))
    )
    room_images = {}
    for building in BUILDING_ENTRIES:
        room_image = load_image(
            str(Path(__file__).with_name(building["image"]))
        )
        if room_image.w != CANVAS_WIDTH or room_image.h != CANVAS_HEIGHT:
            raise RuntimeError(
                f"Interior background for {building['key']} must be 800x600"
            )
        room_images[building["key"]] = room_image
    player_sprite = load_image(
        str(Path(__file__).with_name("player_walk_animation_sprite.png"))
    )
    exit_button = load_image(str(Path(__file__).with_name("button_exit.png")))

    if (
        player_sprite.w % PLAYER_FRAME_COLUMNS
        or player_sprite.h % PLAYER_FRAME_ROWS
    ):
        raise RuntimeError("Player walking sprite must use a 4x4 frame grid")

    for image, label in (
        (player_sprite, "player walking sprite"),
        (exit_button, "exit button"),
    ):
        result = SDL_SetTextureBlendMode(image.texture, SDL_BLENDMODE_BLEND)
        if result != 0:
            raise RuntimeError(
                f"Could not enable alpha blending for {label}: SDL error {result}"
            )

    pressed_keys = set()
    player_x = CANVAS_WIDTH / 2
    player_feet_y = 540
    direction_row = 0  # Front-facing row.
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
                and _contains_click(
                    EXIT_BUTTON_REGION, event.x, event.y
                )
            ):
                return "title_ui"

        building = (
            _find_building_door(player_x, player_feet_y)
            if SDLK_UP in pressed_keys
            else None
        )
        if building is not None:
            outside_position = (player_x, player_feet_y)
            pressed_keys.clear()
            result = _run_interior(
                building,
                room_images[building["key"]],
                player_sprite,
                exit_button,
            )
            if result != "outside":
                return result

            player_x, player_feet_y = outside_position
            direction_row = 0
            walk_elapsed = 0.0
            previous_time = monotonic()
            continue

        move_x = int(SDLK_RIGHT in pressed_keys) - int(
            SDLK_LEFT in pressed_keys
        )
        move_y = int(SDLK_DOWN in pressed_keys) - int(
            SDLK_UP in pressed_keys
        )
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
        center_x, center_y, width, height = EXIT_BUTTON_REGION
        exit_button.draw(center_x, center_y, width, height)
        update_canvas()
        delay(0.01)
