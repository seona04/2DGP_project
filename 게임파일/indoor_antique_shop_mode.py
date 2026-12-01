"""Entry point and room configuration for the antique shop interior."""

from pathlib import Path

from pico2d import load_image


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
_ROOM_IMAGE = None


BUILDING = {
    "key": "antique_shop",
    "image": "indoor_antique_shop.png",
    "door_x": 158,
    "door_y": 286,
    "npcs": (
        {"id": "alice", "x": 320, "feet_y": 355},
        {"id": "edward", "x": 445, "feet_y": 355},
    ),
    "obstacles": (
        (45, 55, 230, 238),
        (455, 55, 755, 305),
        (125, 405, 300, 505),
        (505, 405, 700, 505),
    ),
}


def _load_room_image():
    global _ROOM_IMAGE
    if _ROOM_IMAGE is None:
        _ROOM_IMAGE = load_image(
            str(Path(__file__).with_name(BUILDING["image"]))
        )
        if _ROOM_IMAGE.w != CANVAS_WIDTH or _ROOM_IMAGE.h != CANVAS_HEIGHT:
            raise RuntimeError("The antique shop interior must be 800x600")
    return _ROOM_IMAGE


def run(scene_runner, player_sprite, npc_sprite, dialogue_ui,
        finish_dialogue_ui, portrait_background, noah_portrait, token_icon,
        count_digits, font, small_font, state):
    return scene_runner(
        BUILDING,
        _load_room_image(),
        player_sprite,
        npc_sprite,
        dialogue_ui,
        finish_dialogue_ui,
        portrait_background,
        noah_portrait,
        token_icon,
        count_digits,
        font,
        small_font,
        state,
    )
