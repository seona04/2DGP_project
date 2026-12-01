import TUK_logo_mode
import different_game1_after_mode
import different_start_mode
import evidence_summary_mode
import explanation_mode
import game_ending_mode
import game_story_mode
import npc_investigation_mode
import settings_mode
import suspect_arrest_mode
import suspect_arrest_result_mode
import title_mode
import title_UI_mode

from pico2d import (
    close_canvas,
    open_canvas,
)


def main():
    open_canvas(800, 600)
    running = TUK_logo_mode.run()
    if running:
        running = title_mode.run()

    if running:
        mode = "title_ui"
        while mode != "exit":
            if mode == "title_ui":
                mode = title_UI_mode.run()
            elif mode == "game_story":
                mode = game_story_mode.run()
            elif mode == "settings":
                mode = settings_mode.run()
            elif mode == "different_start":
                mode = different_start_mode.run()
            elif mode == "different_game":
                mode = different_game1_after_mode.run()
            elif mode == "evidence_summary":
                mode = evidence_summary_mode.run()
            elif mode == "npc_investigation":
                mode = npc_investigation_mode.run()
            elif mode == "suspect_arrest":
                mode = suspect_arrest_mode.run()
            elif mode == "suspect_arrest_result":
                mode = suspect_arrest_result_mode.run(
                    suspect_arrest_mode.SELECTED_SUSPECT_ID
                )
            elif mode == "explanation":
                mode = explanation_mode.run()
            elif mode == "game_ending":
                mode = game_ending_mode.run()
            else:
                raise RuntimeError(f"Unknown screen mode: {mode}")

    close_canvas()


if __name__ == "__main__":
    main()
