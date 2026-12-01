from pathlib import Path

import title_UI_mode
import title_music
from pico2d import load_image


def run():
    title_music.start()
    title = load_image(str(Path(__file__).with_name("title.png")))
    running = title_UI_mode.transition_from_title(title)
    if not running:
        title_music.stop()
    return running
