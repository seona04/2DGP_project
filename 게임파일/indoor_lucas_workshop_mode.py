"""Entry point and room configuration for Lucas's workshop interior."""

from pathlib import Path

from pico2d import load_image


CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
_ROOM_IMAGE = None


BUILDING = {
    "key": "lucas_workshop",
    "image": "indoor_lucas_workshop.png",
    "door_x": 668,
    "door_y": 286,
    "npcs": (
        {
            "id": "lucas",
            "x": 425,
            "feet_y": 360,
            "action": "repair_watch",
        },
    ),
    "obstacles": (
        (45, 55, 200, 270),
        (205, 55, 740, 205),
        (210, 205, 690, 355),
        (45, 325, 190, 505),
        (605, 325, 755, 510),
    ),
}


def _load_room_image():
    global _ROOM_IMAGE
    if _ROOM_IMAGE is None:
        _ROOM_IMAGE = load_image(
            str(Path(__file__).with_name(BUILDING["image"]))
        )
        if _ROOM_IMAGE.w != CANVAS_WIDTH or _ROOM_IMAGE.h != CANVAS_HEIGHT:
            raise RuntimeError("Lucas's workshop interior must be 800x600")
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
