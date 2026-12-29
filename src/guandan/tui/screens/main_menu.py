"""主菜单屏。"""
from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical
from textual.widgets import Button, Footer, Header, Static

from ...storage import consume_profile_error
from .storage_screen import StorageScreen
from ...lang import tr


class MainMenuScreen(StorageScreen):
    """主菜单。"""

    CSS = """
    MainMenuScreen {
        align: center middle;
        background: #101512;
        color: #eee8d9;
    }

    #home-center {
        width: 100%;
        height: 1fr;
        align: center middle;
    }

    #home-shell {
        width: 90;
        max-width: 96;
        height: 28;
        max-height: 28;
        padding: 1 2;
        border: round #d6b35a;
        background: #18211d;
    }

    #brand-panel {
        width: 35;
        min-width: 30;
        padding: 1 2 1 1;
    }

    #action-panel {
        width: 42;
        min-width: 34;
        padding: 1 1 1 2;
        border-left: solid #344237;
    }

    #title {
        width: 100%;
        text-align: center;
        text-style: bold;
        color: #ffd978;
        padding-bottom: 1;
    }

    #subtitle {
        width: 100%;
        text-align: center;
        color: #9fb7a6;
        padding-bottom: 1;
    }

    #seat-card {
        width: 100%;
        height: auto;
        padding: 1 2;
        margin-top: 1;
        border: round #60765f;
        background: #111815;
    }

    #seat-title {
        width: 100%;
        text-align: center;
        color: #d6b35a;
        text-style: bold;
        padding-bottom: 1;
    }

    #seat-map {
        width: 100%;
        text-align: center;
        color: #eee8d9;
        padding-bottom: 1;
    }

    #table-note {
        width: 100%;
        text-align: center;
        color: #8fa496;
    }

    #rule-strip {
        width: 100%;
        margin-top: 1;
        padding: 1 2;
        border: tall #344237;
        color: #cdd7c8;
        background: #121a17;
    }

    #action-title {
        width: 100%;
        text-align: center;
        text-style: bold;
        color: #f2d98b;
        padding-bottom: 1;
    }

    .menu-button {
        width: 100%;
        margin-bottom: 1;
    }

    #btn-quit {
        margin-top: 1;
    }

    #status-line {
        width: 100%;
        margin-top: 1;
        color: #8fa496;
        text-align: center;
    }
    """

    BINDINGS = [
        ("1", "new_game", tr("开始新局")),
        ("2", "load_save", tr("继续上次的牌局")),
        ("3", "history", tr("历史战绩")),
        ("4", "rules", tr("规则说明")),
        ("5", "quit", tr("退出")),
        ("q", "quit", tr("退出")),
    ]

    def __init__(self) -> None:
        super().__init__()
        # Identity of the save shown in the overwrite confirmation dialog.
        self._conflict_savegame_id: str | None = None
        self._conflict_revision: int | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Center(id="home-center"):
            with Horizontal(id="home-shell"):
                with Vertical(id="brand-panel"):
                    yield Static(tr("掼蛋"), id="title")
                    yield Static(tr("本地四人牌局"), id="subtitle")
                    with Vertical(id="seat-card"):
                        yield Static(tr("座位"), id="seat-title")
                        yield Static(tr("        西\n\n南              北\n\n        东"), id="seat-map")
                        yield Static(tr("你默认坐东，队友在西"), id="table-note")
                    yield Static(tr("逆时针行牌 · 双副牌 · 逢人配"), id="rule-strip")
                with Vertical(id="action-panel"):
                    yield Static(tr("牌局大厅"), id="action-title")
                    notice = consume_profile_error()
                    if notice:
                        yield Static(tr("⚠ 玩家数据异常：{notice}").format(notice=notice), id="storage-warning")
                    yield Button(tr("1  开始新局"), id="btn-new", variant="primary", classes="menu-button")
                    yield Button(tr("2  继续上次的牌局"), id="btn-load", classes="menu-button")
                    yield Button(tr("3  历史战绩"), id="btn-history", classes="menu-button")
                    yield Button(tr("4  规则说明"), id="btn-rules", classes="menu-button")
                    yield Button(tr("5  退出"), id="btn-quit", variant="error", classes="menu-button")
                    yield Static(tr("选择后进入对应页面"), id="status-line")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#btn-new", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "btn-new":
            self.action_new_game()
        elif bid == "btn-load":
            self.action_load_save()
        elif bid == "btn-history":
            self.action_history()
        elif bid == "btn-rules":
            self.action_rules()
        elif bid == "btn-quit":
            self.action_quit()

    def action_new_game(self) -> None:
        self._start_storage(self._read_existing, self._existing_loaded)

    @staticmethod
    def _read_existing() -> object:
        from ...storage import has_savegame, load_game
        has_save = has_savegame()
        return has_save, load_game() if has_save else None

    def _existing_loaded(self, payload: object) -> None:
        from .confirm import ConfirmModal
        from .error import ErrorModal
        data, error = payload if isinstance(payload, tuple) else (None, ValueError(tr("存档结果无效")))
        if error:
            self.app.push_screen(ErrorModal(str(error), title=tr("无法检查存档")))
            return
        has_save, savegame = data
        if has_save:
            # Remember which save the user is looking at: the destructive
            # branch must not remove a save another process wrote in the
            # meantime (parallel GUI/TUI is a documented feature).
            self._conflict_savegame_id = savegame.get("game_id") if savegame else None
            self._conflict_revision = savegame.get("revision", 0) if savegame else None
            self.app.push_screen(
                ConfirmModal(
                    tr("已有未完成存档"),
                    tr("继续旧存档、覆盖并开始新局，或取消？"),
                    (
                        ("continue", tr("继续旧存档"), "primary"),
                        ("overwrite", tr("覆盖并开始新局"), "error"),
                        ("cancel", tr("取消"), "default"),
                    ),
                ),
                self._resolve_new_game_conflict,
            )
            return
        self._open_difficulty()

    def _resolve_new_game_conflict(self, action: str | None) -> None:
        if action == "continue":
            self.action_load_save()
            return
        if action != "overwrite":
            return
        from ...storage import delete_savegame
        game_id, revision = self._conflict_savegame_id, self._conflict_revision
        self._start_storage(lambda: delete_savegame(expected_game_id=game_id,
                                                   expected_revision=revision), self._existing_deleted)

    def _existing_deleted(self, payload: object) -> None:
        _, error = payload if isinstance(payload, tuple) else (None, ValueError(tr("存档结果无效")))
        if error:
            from .error import ErrorModal
            self.app.push_screen(ErrorModal(str(error), title=tr("无法覆盖存档")))
        else:
            self._open_difficulty()

    def _open_difficulty(self) -> None:
        from .difficulty import DifficultySelectScreen

        self.app.push_screen(DifficultySelectScreen())

    def action_load_save(self) -> None:
        from .load_save import LoadSaveScreen

        self.app.push_screen(LoadSaveScreen())

    def action_history(self) -> None:
        from .history import HistoryScreen

        self.app.push_screen(HistoryScreen())

    def action_rules(self) -> None:
        from .rule import RuleScreen

        self.app.push_screen(RuleScreen())

    def action_quit(self) -> None:
        self.app.exit()
