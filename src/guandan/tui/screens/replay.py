"""TUI screen for stepping through a completed game's event stream."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Static

from ...engine.events import Event
from ...engine.state import SEAT_NAMES, IllegalPlayError
from ...ui.formatting import card_label
from ...ui.history import history_statistics_text
from ...ui.replay import ReplayCursor, replay_event_text, replay_state_text
from ...lang import tr


class ReplayScreen(Screen):
    """Show an event timeline and the reconstructed state at each step."""

    CSS = """
    ReplayScreen {
        background: #101512;
        color: #eee8d9;
    }
    #replay-shell {
        width: 100%;
        height: 1fr;
        padding: 1 2;
    }
    #replay-title {
        height: 1;
        text-align: center;
        color: #ffd978;
        text-style: bold;
    }
    #replay-meta { height: 2; text-align: center; color: #9fb7a6; }
    #replay-state {
        height: 3;
        padding: 0 1;
        border: tall #344237;
        background: #121a17;
    }
    #replay-table {
        height: 10;
        padding: 0 1;
        border: tall #60765f;
        background: #111815;
        overflow: auto auto;
    }
    #replay-scroll {
        height: 1fr;
        min-height: 6;
        padding: 0 1;
        border: tall #344237;
    }
    #replay-controls { height: 3; }
    #replay-controls Button { width: 13; min-width: 13; margin: 0 1; }
    #btn-replay-back { width: 28; margin-top: 1; }
    """

    BINDINGS = [
        ("left", "previous", tr("上一步")),
        ("right", "next", tr("下一步")),
        ("home", "first", tr("首步")),
        ("end", "last", tr("末步")),
        ("space", "toggle_auto", tr("自动播放")),
        ("escape", "back", tr("返回战绩")),
    ]

    def __init__(self, history: dict, *, cursor: ReplayCursor | None = None) -> None:
        super().__init__()
        self._history = history
        self._events: list[Event] = list(history.get("events", []))
        if not self._events:
            raise ValueError("history has no events")
        try:
            self._cursor = cursor or ReplayCursor(
                self._events, ruleset_version=history.get("ruleset_version", 1)
            )
        except (IllegalPlayError, ValueError) as exc:
            # Normalise engine errors to ValueError so screen constructors only
            # ever signal "unusable history" one way. Without this an
            # IllegalPlayError escapes the message handler and Textual exits.
            raise ValueError("history event stream cannot be replayed") from exc
        self._autoplay = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="replay-shell"):
            yield Static(tr("🔁 对局回放"), id="replay-title")
            yield Static("", id="replay-meta")
            yield Static("", id="replay-state")
            yield Static("", id="replay-table")
            with VerticalScroll(id="replay-scroll", can_focus=False):  # else it takes Home, End and the arrows
                yield Static("", id="replay-timeline")
            with Center():
                with Horizontal(id="replay-controls"):
                    yield Button(tr("首步"), id="btn-replay-first")
                    yield Button(tr("上一步"), id="btn-replay-previous")
                    yield Button(tr("自动播放"), id="btn-replay-auto")
                    yield Button(tr("下一步"), id="btn-replay-next", variant="primary")
                    yield Button(tr("末步"), id="btn-replay-last")
            with Center():
                yield Button(tr("← 返回战绩"), id="btn-replay-back")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#replay-title", Static).styles.text_style = "bold"
        self.query_one("#replay-title", Static).styles.color = "yellow"
        self._refresh()

    def set_event_index(self, index: int) -> None:
        self._cursor.set_index(index)
        self._refresh()

    @property
    def _event_index(self) -> int:
        return self._cursor.index

    def action_first(self) -> None:
        self.set_event_index(0)

    def action_previous(self) -> None:
        self.set_event_index(self._event_index - 1)

    def action_next(self) -> None:
        self.set_event_index(self._event_index + 1)

    def action_last(self) -> None:
        self.set_event_index(len(self._events) - 1)

    def action_toggle_auto(self) -> None:
        self._autoplay = not self._autoplay
        if self._autoplay:
            if self._event_index == len(self._events) - 1:
                self._cursor.set_index(0)
                self._refresh()
            self.set_timer(0.7, self._auto_step)
        self._refresh()

    def _auto_step(self) -> None:
        if not self._autoplay:
            return
        if self._event_index >= len(self._events) - 1:
            self._autoplay = False
            self._refresh()
            return
        self.set_event_index(self._event_index + 1)
        self.set_timer(0.7, self._auto_step)

    def action_back(self) -> None:
        self.app.pop_screen()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        actions = {
            "btn-replay-first": self.action_first,
            "btn-replay-previous": self.action_previous,
            "btn-replay-auto": self.action_toggle_auto,
            "btn-replay-next": self.action_next,
            "btn-replay-last": self.action_last,
            "btn-replay-back": self.action_back,
        }
        button_id = event.button.id
        if button_id is None:
            return
        action = actions.get(button_id)
        if action is not None:
            action()

    def _refresh(self) -> None:
        state = self._cursor.state
        self.query_one("#replay-meta", Static).update(
            tr("{played_at} · 第 {x} / {n_events} 个事件\n{history_statistics_text}").format(played_at=self._history.get('played_at', '-')[:19].replace("T", " "), x=self._event_index + 1, n_events=len(self._events), history_statistics_text=history_statistics_text(self._history))
        )
        self.query_one("#replay-state", Static).update(replay_state_text(state))
        hands = []
        for seat, cards in enumerate(state.hands):
            card_text = " ".join(card_label(card) for card in cards) or tr("已出完")
            hands.append(tr("{seat}家 {n_cards:2d} 张 | {card_text}").format(seat=SEAT_NAMES[seat], n_cards=len(cards), card_text=card_text))
        table_text = tr("等待先手")
        if state.table:
            table_text = " ".join(card_label(card) for card in state.table[-1].cards)
        self.query_one("#replay-table", Static).update(
            tr("四家手牌\n") + "\n".join(hands) + tr("\n当前桌面 | {table_text}").format(table_text=table_text)
        )
        timeline = "\n".join(
            f"{'▶' if index == self._event_index else ' '} {index + 1:>3}. "
            f"{replay_event_text(event)}"
            for index, event in enumerate(self._events)
        )
        self.query_one("#replay-timeline", Static).update(timeline)
        self.call_after_refresh(
            self.query_one("#replay-scroll").scroll_to, y=max(0, self._event_index - 2), animate=False
        )
        self.query_one("#btn-replay-first", Button).disabled = self._event_index == 0
        self.query_one("#btn-replay-previous", Button).disabled = self._event_index == 0
        self.query_one("#btn-replay-next", Button).disabled = self._event_index == len(self._events) - 1
        self.query_one("#btn-replay-last", Button).disabled = self._event_index == len(self._events) - 1
        self.query_one("#btn-replay-auto", Button).label = (
            tr("暂停") if self._autoplay else tr("自动播放")
        )


__all__ = ["ReplayScreen"]
