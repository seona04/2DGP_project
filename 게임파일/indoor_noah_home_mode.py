"""Entry point and room configuration for Noah's home interior."""

from pathlib import Path

from pico2d import load_image


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
_ROOM_IMAGE = None


BUILDING = {
    "key": "noah_home",
    "image": "indoor_noah_home.png",
    "door_x": 435,
    "door_y": 192,
    "npcs": (
        {
            "id": "noah",
            "x": 675,
            "feet_y": 260,
            "talk_feet_y": 295,
            "action": "read_book",
        },
    ),
    "obstacles": (
        (45, 55, 215, 345),
        (325, 55, 480, 235),
        (515, 55, 755, 275),
        (480, 325, 700, 465),
        (45, 375, 225, 505),
        (710, 430, 760, 520),
    ),
}


def _load_room_image():
    global _ROOM_IMAGE
    if _ROOM_IMAGE is None:
        _ROOM_IMAGE = load_image(
            str(Path(__file__).with_name(BUILDING["image"]))
        )
        if _ROOM_IMAGE.w != CANVAS_WIDTH or _ROOM_IMAGE.h != CANVAS_HEIGHT:
            raise RuntimeError("Noah's home interior must be 800x600")
    return _ROOM_IMAGE


def run(scene_runner, player_sprite, npc_sprites, action_sprites, dialogue_ui,
        finish_dialogue_ui, portrait_background, dialogue_portraits, token_icon,
        count_digits, font, small_font, ending_image, fade_overlay, title_font,
        state):
    return scene_runner(
        BUILDING,
        _load_room_image(),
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
