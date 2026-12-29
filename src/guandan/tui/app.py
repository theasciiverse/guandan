"""TUI App 主入口。"""
from __future__ import annotations

from contextlib import suppress

from textual.app import App
from textual.binding import Binding

from .. import version_label
from ..storage import history_exists, reconcile_settlements
from .screens.main_menu import MainMenuScreen
from ..lang import tr


class GuandanApp(App):
    """掼蛋 TUI App。"""

    TITLE = tr("掼蛋")
    SUB_TITLE = f"{version_label()} · Public Beta"
    # Textual's palette has no texts of ours: themes, and screenshots saved to the desktop
    ENABLE_COMMAND_PALETTE = False
    # up and down go through the buttons of a page; at the table they move over the cards
    BINDINGS = [
        Binding("down", "app.focus_next", show=False),
        Binding("up", "app.focus_previous", show=False),
    ]
    # screens lower than this get their buttons in one line each
    VERTICAL_BREAKPOINTS = [(0, "-low"), (36, "-high")]
    CSS = """
    Screen.-low Button { height: 1; min-height: 1; border: none; }
    Screen.-low Button:focus { background: #d6b35a; color: #101010; }
    Screen.-low #home-shell { width: 100%; max-width: 90; height: 100%; max-height: 24; padding: 0 1; }
    Screen.-low #brand-panel { width: 1fr; padding: 0 1; }
    Screen.-low #action-panel { width: 1fr; padding: 1; }
    Screen.-low #subtitle, Screen.-low #seat-map, Screen.-low #seat-title { padding-bottom: 0; }
    Screen.-low #title { padding: 0; }
    Screen.-low #seat-card { padding: 0 1; margin: 0; }
    Screen.-low #rule-strip { margin: 0; padding: 0 1; }
    Screen.-low #diff-shell { width: 100%; max-width: 92; padding: 0 1; }
    Screen.-low #diff-summary { width: 28; padding: 1 1 1 0; }
    Screen.-low #diff-options { width: 1fr; padding: 1 0 1 1; }
    Screen.-low #level-card { height: 4; padding: 0 1; margin: 0; }
    Screen.-low #level-title { padding: 0; }
    Screen.-low #diff-note { padding: 0 1; }
    Screen.-low #hist-box { padding: 1 2; height: auto; }
    Screen.-low #hist-scroll { padding: 0 1; width: 100%; }
    Screen.-low #replay-shell { padding: 0 1; }
    Screen.-low #replay-table { height: auto; max-height: 10; border: none; }
    Screen.-low #replay-state { height: 1; border: none; }
    Screen.-low #replay-scroll { min-height: 4; }
    Screen.-low #replay-controls { height: 1; }
    Screen.-low #btn-replay-back { margin: 0; }
    Screen.-low .tribute-card { margin: 0; }
    /* leave the hand in sight while a card is chosen */
    TributeChoiceModal { align: center top; }
    TributeChoiceModal.-low #tribute-choice-box { width: 40; height: 14; padding: 0 1; border: round #d6b35a; }
    TributeChoiceModal.-low #tribute-choice-title { margin: 0; }
    TributeChoiceModal.-low #tribute-cancel { margin: 0; }
    #replay-controls { width: 100%; align-horizontal: center; }
    #rule-box, #load-box { padding: 0 2; }
    #tribute-choice-box { max-height: 28; }
    """

    def on_mount(self) -> None:
        # Finish any settlement a previous run could not complete, so history
        # and statistics cannot stay permanently divergent after a crash.
        with suppress(OSError, ValueError):
            reconcile_settlements(history_has_game=history_exists)
        self.push_screen(MainMenuScreen())

    async def action_quit(self) -> None:
        from .screens.game import GameScreen

        for screen in reversed(self.screen_stack):
            if isinstance(screen, GameScreen):
                screen.request_leave(quit_app=True)
                return
        self.exit()


def run() -> int:
    """启动 TUI。"""
    app = GuandanApp()
    return app.run() or 0


if __name__ == "__main__":
    import sys

    sys.exit(run())
