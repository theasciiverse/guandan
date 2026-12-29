"""牌桌屏（M1 核心，M2 接入 AI 包，M5 存储集成，M6 TUI 优化）。"""
from __future__ import annotations

from typing import List, Optional, Sequence

from rich.cells import cell_len
from rich.markup import escape
from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Grid, Horizontal, Vertical
from textual.events import Click, Resize
from textual.message import Message
from textual.screen import Screen
from textual.timer import Timer
from textual.widgets import Button, Footer, Header, Static

from ...engine.card import RANK_A, Card, Suit
from ...engine.events import (
    Pass,
    TurnPlayed,
)
from ...engine.hand import Pattern, PatternType, comparison_rank, sort_cards_by_strength
from ...engine.rules.tributes import apply_tribute_flow
from ...engine.state import (
    SEAT_NAMES,
    GameState,
)
from ...engine.trick import (
    current_trick_actions,
)
from ...storage.savegame import SaveConflictError
from ...ui.background import TurnController, TurnResult, TurnStateOwner, run_turn
from ...ui.hand_organizer import HandOrganizer, remap_selected_indices
from ...ui.session import GameSession, card_indices_for_selection
from ...session_log import SEATS, TableLog, cards_code, log
from ..layout import FULL_COLUMNS, FULL_LINES, RECOMMENDED_COLUMNS
from ...lang import english, tr


class OpponentWidget(Static):
    """显示对手一方的信息：名字 + 剩余张数 + AI 等级。"""

    DEFAULT_CSS = """
    OpponentWidget {
        width: 1fr;
        height: 4;
        content-align: center middle;
        border: round #60765f;
        background: #111815;
        color: #eee8d9;
        padding: 0 1;
    }
    """

    def __init__(self, player: int, seat_name: str, ai_label: str, **kwargs) -> None:
        super().__init__(tr("[X] AI\n27 张"), **kwargs)
        self._player = player
        self._seat_name = seat_name
        self._ai_label = ai_label
        self._hand_size = 27
        self._finished = False
        self._is_turn = False

    def on_mount(self) -> None:
        self._do_render()

    def update_state(
        self, hand_size: int, finished: bool, is_turn: bool
    ) -> None:
        self._hand_size = hand_size
        self._finished = finished
        self._is_turn = is_turn
        self._do_render()

    def _do_render(self) -> None:
        marker = tr(" [bold #ffd978]行动中[/bold #ffd978]") if self._is_turn else ""
        done = tr("[green]已出完[/green]") if self._finished else tr("{hand_size:2d} 张").format(hand_size=self._hand_size)
        claim = _claim_badge(self._hand_size) if not self._finished else ""
        text = (
            tr("[bold #ffd978]{seat_name}家[/bold #ffd978] [dim]{ai_label}[/dim]{marker}\n{done}{claim}").format(seat_name=self._seat_name, ai_label=self._ai_label, marker=marker, done=done, claim=claim)
        )
        self.update(text)


def _tui_card(card: Card, *, selected: bool = False, cursor: bool = False, wild: bool = False) -> str:
    """终端专用牌面：用中文花色、符号和固定底色降低对终端配色的依赖。"""
    if card.is_big_joker:
        body = tr("大王", "tile") if english() else tr("大王")
        style = "bold #101010 on #ffd84d"
    elif card.is_small_joker:
        body = tr("小王", "tile") if english() else tr("小王")
        style = "bold #101010 on #ffd84d"
    else:
        suit_meta = {
            Suit.HEARTS: (tr("红"), "♥", "bold #fff4f4 on #7a1f1f"),
            Suit.DIAMONDS: (tr("方"), "♦", "bold #fff4ff on #733078"),
            Suit.SPADES: (tr("黑"), "♠", "bold #101010 on #e5e5e5"),
            Suit.CLUBS: (tr("梅"), "♣", "bold #10201c on #65d4bf"),
        }[card.suit]
        suit_text, suit_symbol, style = suit_meta
        body = f"{suit_text}{_rank_label(card)}{suit_symbol}"

    label = tr("{body}配").format(body=body) if wild else body

    if selected and cursor:
        return _styled_card("bold #101010 on #ffd84d", f"▶{label}✓")
    if selected:
        return _styled_card("bold #101010 on #ffd84d", f"✓{label}✓")
    if cursor:
        return _styled_card("bold #ffffff on #2457d6", f"▶{label}◀")
    if wild:
        return _styled_card("bold #101010 on #75d575", f"★{label}")
    return _styled_card(style, f" {label} ")


def _styled_card(style: str, text: str) -> str:
    return f"[{style}]{escape(text)}[/]"


def _rank_label(card: Card) -> str:
    if card.rank == 14:
        return "A"
    if card.rank == 13:
        return "K"
    if card.rank == 12:
        return "Q"
    if card.rank == 11:
        return "J"
    return str(card.rank)


def _rank_value_label(rank: int) -> str:
    if rank == 101:
        return tr("大王")
    if rank == 100:
        return tr("小王")
    if rank == 14:
        return "A"
    if rank == 13:
        return "K"
    if rank == 12:
        return "Q"
    if rank == 11:
        return "J"
    return str(rank)


def _claim_badge(hand_size: int) -> str:
    if hand_size == 1:
        label = tr("报单")
    elif hand_size == 2:
        label = tr("报双")
    elif 0 < hand_size <= 10:
        label = tr("报{hand_size}张").format(hand_size=hand_size)
    else:
        return ""
    return f"  [bold #ffe89a on #604814] {label} [/bold #ffe89a on #604814]"


def _pattern_type_label(pattern_type: PatternType) -> str:
    return {
        PatternType.SINGLE: tr("单张"),
        PatternType.PAIR: tr("对子"),
        PatternType.TRIPLE: tr("三张"),
        PatternType.TRIPLE_PAIR: tr("三带二"),
        PatternType.STRAIGHT: tr("顺子"),
        PatternType.PAIR_SEQUENCE: tr("连对"),
        PatternType.TRIPLE_SEQUENCE: tr("钢板"),
        PatternType.BOMB: tr("炸弹"),
        PatternType.STRAIGHT_FLUSH: tr("同花顺"),
        PatternType.FOUR_JOKERS: tr("四王炸"),
    }[pattern_type]


def _cards_text(cards: Sequence[Card]) -> str:
    return " ".join(card.compact for card in cards)


def _pattern_summary(pattern: Pattern, level: int) -> str:
    base_rank = _rank_value_label(pattern.rank)
    effective = comparison_rank(pattern, level)
    rank_text = tr("{base_rank}(级牌)").format(base_rank=base_rank) if effective != pattern.rank else base_rank
    return (
        tr("{kind} · 主牌 {rank_text} · 张数 {n_cards} · [{cards}]").format(kind=_pattern_type_label(pattern.type), rank_text=rank_text, n_cards=len(pattern.cards), cards=_cards_text(pattern.cards))
    )


def _play_rejection_message(selected: list[Card], pattern: Pattern, table_top: Pattern, level: int) -> str:
    return (
        tr("不能压过桌面：你选 [{cards}]，识别为 {summary}；桌面最大为 {summary2}；当前级牌 {rank} 会参与单/对/三/三带二/炸弹点数比较").format(cards=_cards_text(selected), summary=_pattern_summary(pattern, level), summary2=_pattern_summary(table_top, level), rank=_rank_value_label(level))
    )


def _wild_card_from_hands(level: int, hands: list[list[Card]]) -> Optional[Card]:
    for hand in hands:
        for card in hand:
            if card.rank == level and card.suit == Suit.HEARTS:
                return card
    return None


class PlayerStatusWidget(Static):
    """显示玩家自己的状态。"""

    DEFAULT_CSS = """
    PlayerStatusWidget {
        width: 1fr;
        height: 4;
        content-align: center middle;
        border: round #d6b35a;
        background: #18211d;
        color: #eee8d9;
        padding: 0 1;
    }
    """

    def update_state(self, seat_name: str, hand_size: int, is_turn: bool) -> None:
        marker = tr(" [bold #ffd978]行动中[/bold #ffd978]") if is_turn else ""
        self.update(
            tr("[bold #ffd978]{seat_name}家[/bold #ffd978] [dim]你[/dim]{marker}\n{hand_size:2d} 张{claim_badge}").format(seat_name=seat_name, marker=marker, hand_size=hand_size, claim_badge=_claim_badge(hand_size))
        )


class TableWidget(Static):
    """中央出牌区。"""

    DEFAULT_CSS = """
    TableWidget {
        height: 12;
        border: round #d6b35a;
        padding: 1 2;
        background: #121a17;
        color: #eee8d9;
    }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(tr("（空）"), **kwargs)
        self._table_patterns: List[Pattern] = []
        self._players: List[int] = []
        self._passed: List[int] = []  # 对当前桌顶已过牌的玩家
        self._seat_actions: dict[int, tuple[str, Pattern | None]] = {}
        self._tribute_notice = ""
        self._seat_rows: dict[int, tuple[str, str, int, bool]] = {}
        self._result = ""

    def on_mount(self) -> None:
        self._do_render()

    def update_table(
        self,
        patterns: List[Pattern],
        players: List[int],
        passed: Optional[List[int]] = None,
        seat_actions: Optional[dict[int, tuple[str, Pattern | None]]] = None,
        tribute_notice: str = "",
        seat_rows: Optional[dict[int, tuple[str, str, int, bool]]] = None,
        result: str = "",
    ) -> None:
        """With seat_rows (name, role, cards left, to play) the seats are in the table, not around it."""
        self._seat_rows = seat_rows or {}
        self._result = result
        self._table_patterns = patterns
        self._players = players
        self._passed = passed if passed is not None else []
        self._seat_actions = dict(seat_actions or {})
        self._tribute_notice = tribute_notice
        self._do_render()

    def _pattern_str(self, p: Pattern) -> str:
        if p.type == PatternType.SINGLE:
            return _tui_card(p.cards[0])
        if p.type == PatternType.PAIR and not english():
            return tr("对{card}").format(card=_tui_card(p.cards[0]))
        cards_str = " ".join(_tui_card(c) for c in p.cards)
        return f"{_pattern_type_label(p.type)}  {cards_str}"

    def _do_render(self) -> None:
        if self._result:
            self.update(self._result)
            return
        top_player = self._players[-1] if self._table_patterns and self._players else None
        title = tr("[bold #d6b35a]当前轮[/bold #d6b35a]")
        if top_player is not None:
            title += tr(" · [bold]最大 {seat}家[/bold]").format(seat=SEAT_NAMES[top_player])
        elif self._seat_rows:
            title += " · " + tr("[dim]桌面空，等待先手出牌[/dim]")
        lines = [title]
        if self._tribute_notice:
            lines.append(f"[bold #f6d779]{escape(self._tribute_notice)}[/bold #f6d779]")
        if not self._seat_rows and not self._table_patterns and not self._passed and not self._seat_actions:
            lines.extend(("", tr("[dim]桌面空，等待先手出牌[/dim]")))
            self.update("\n".join(lines))
            return

        actions = dict(self._seat_actions)
        if not actions:
            actions.update({player: ("pass", None) for player in self._passed})
            actions.update(
                {player: ("play", pattern) for player, pattern in zip(self._players, self._table_patterns)}
            )

        if self._seat_rows:
            room = self.app.size.height >= 30
            for who in (0, 3, 2, 1):
                if room:
                    lines.append("")
                lines.append(self._seat_line(who, actions.get(who), who == top_player))
            self.update("\n".join(lines))
            return

        for who in (0, 3, 2, 1):
            action = actions.get(who)
            seat = f"[#9fb7a6]{SEAT_NAMES[who]}:[/#9fb7a6]"
            marker = tr(" [bold #ffd978]最大[/bold #ffd978]") if who == top_player else ""
            if action is None:
                lines.append(f"  {seat}{marker} [dim]--[/dim]")
                continue
            kind, pattern = action
            if kind == "pass":
                lines.append(tr("  {seat}{marker} [dim]过牌[/dim]").format(seat=seat, marker=marker))
            elif pattern is not None:
                lines.append(f"  {seat}{marker} {self._pattern_str(pattern)}")
            else:
                lines.append(f"  {seat}{marker} [dim]--[/dim]")
        self.update("\n".join(lines))


    def _seat_line(self, who: int, action: tuple[str, Pattern | None] | None, top: bool) -> str:
        """One line for a player: whose turn, name, role, cards left, what they did in this trick."""
        name, role, left, to_play = self._seat_rows[who]
        style = "bold #ffd978" if to_play else "#9fb7a6"
        out = tr("已出完")
        count = f"{left:>{cell_len(out)}}" if left else f"[green]{out}[/green]"
        if 0 < left <= 10:
            count = f"[bold #ffe89a on #604814]{count}[/]"
        line = f"{'▶' if to_play else ' '} [{style}]{_padded(name, 6)}[/][dim]{_padded(role, 9)}[/dim]{count}  "
        if action is None:
            return line + "[dim]--[/dim]"
        kind, pattern = action
        if kind == "pass" or pattern is None:
            return line + f"[dim]{tr('过牌')}[/dim]"
        label = _pattern_type_label(pattern.type)
        cards = "".join(_tui_card(card) for card in pattern.cards)
        return line + (f"[bold #ffd978]{label}[/] {cards}" if top else f"{label} {cards}")


def _padded(text: str, width: int) -> str:
    return text + " " * (width - cell_len(text))


class HandWidget(Static):
    """The player's cards. GameScreen holds what is selected; this only reports clicks."""

    class CardClicked(Message):
        def __init__(self, x: int, y: int) -> None:
            super().__init__()
            self.x, self.y = x, y

    def on_click(self, event: Click) -> None:
        offset = event.get_content_offset(self)
        if offset is not None:
            self.post_message(self.CardClicked(offset.x, offset.y))


class GameScreen(TurnStateOwner, Screen):
    """牌桌屏。"""

    DEFAULT_CSS = """
    GameScreen {
        background: #101512;
        color: #eee8d9;
    }

    #game-shell {
        width: 100%;
        height: 1fr;
        padding: 0 1;
        background: #101512;
    }

    #table-layout {
        height: auto;
        grid-size: 3 3;
        grid-columns: 1fr 2fr 1fr;
        grid-rows: 4 12 4;
        grid-gutter: 1 1;
        padding: 1 0;
    }
    #opp-opposite {
        column-span: 3;
    }
    #status-bar {
        height: 4;
        padding: 0 2;
        border: round #60765f;
        background: #18211d;
        color: #cdd7c8;
    }
    #my-hand {
        min-height: 9;
        padding: 1 2;
        border: round #d6b35a;
        background: #0d1412;
        color: #eee8d9;
    }
    #round-actions {
        height: 3;
        align: center middle;
        padding: 0 2;
        background: #101512;
    }
    #btn-next-game {
        width: 28;
        margin-right: 1;
    }
    #btn-organize-hand {
        width: 16;
        margin-right: 1;
    }
    #btn-lock-hand {
        width: 16;
        margin-right: 1;
    }
    #btn-game-back {
        width: 16;
    }
    #action-log {
        height: 4;
        padding: 0 2;
        border: tall #344237;
        background: #121a17;
        color: #9fb7a6;
    }

    /* Below 118x46 the four players are lines in the table and frames go. */
    GameScreen.-compact #game-shell { padding: 0; }
    GameScreen.-compact #status-bar { height: 2; border: none; padding: 0 1; }
    GameScreen.-compact #table-layout { height: 1fr; grid-size: 1 1; grid-columns: 1fr; grid-rows: 1fr; grid-gutter: 0; padding: 0; }
    GameScreen.-compact .around { display: none; }
    GameScreen.-compact TableWidget { height: 1fr; min-height: 7; padding: 0 1; }
    GameScreen.-compact #my-hand { height: auto; min-height: 5; padding: 0 1; }
    GameScreen.-compact #round-actions { height: 1; padding: 0; }
    GameScreen.-compact #round-actions Button { height: 1; min-width: 8; border: none; margin: 0 1; }
    GameScreen.-compact #action-log { height: 2; border: none; padding: 0 1; }
    """

    BINDINGS = [
        Binding("left", "cursor_left", "←", priority=True, show=False),
        Binding("right", "cursor_right", "→", priority=True, show=False),
        Binding("up", "cursor_up", "↑", priority=True, show=False),
        Binding("down", "cursor_down", "↓", priority=True, show=False),
        Binding("space", "toggle_select", tr("选牌"), priority=True),
        Binding("enter", "play", tr("出牌"), priority=True),
        Binding("p", "pass", tr("过牌"), priority=True),
        Binding("t", "hint", tr("提示"), priority=True),
        Binding("s", "organize_hand", tr("理牌"), priority=True),
        Binding("shift+s,S", "reset_organize", tr("默认"), priority=True, show=False),
        Binding("g", "select_group", tr("整组"), priority=True),
        Binding("k", "toggle_lock", tr("锁牌"), priority=True),
        Binding("n", "next_game", tr("下一局"), priority=True, show=False),
        Binding("r", "retry_background", tr("重试"), priority=True, show=False),
        ("?", "rules", tr("规则")),
        ("escape", "back", tr("返回")),
    ]

    def __init__(
        self,
        *args,
        session: GameSession | None = None,
        difficulty: int = 2,
        level: int = 2,
        human: int = 0,
        existing_state: Optional[GameState] = None,
        game_id: Optional[str] = None,
        match_id: Optional[str] = None,
        round_index: int = 1,
        elapsed_seconds: int = 0,
        seed: Optional[int] = None,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.session = session or GameSession(
            difficulty=difficulty,
            level=level,
            human=human,
            existing_state=existing_state,
            game_id=game_id,
            match_id=match_id,
            round_index=round_index,
            elapsed_seconds=elapsed_seconds,
            seed=seed,
        )
        self.message = ""
        # 交互状态（不放在 widget 上以避免 textual 命名冲突）
        self._hand_cards: List[Card] = []
        self._hand_selected_indices: set[int] = set()
        self._hand_cursor = 0
        self._hand_group_starts: frozenset[int] = frozenset()
        # where each card is drawn: (row, first column, width), rows from the top of #my-hand
        self._card_places: list[tuple[int, int, int]] = []
        self._hand_organizer = HandOrganizer()
        self._table_log = TableLog()
        self._turn = TurnController()
        self._ai_running = False
        self._saving = False
        self._leave_requested = False
        self._quit_after_save = False
        self._failed_turn: TurnResult | None = None
        self._tribute_timer: Timer | None = None

    @property
    def difficulty(self) -> int:
        return self.session.difficulty

    @property
    def level(self) -> int:
        return self.session.level

    @property
    def human(self) -> int:
        return self.session.human

    @property
    def state(self) -> Optional[GameState]:
        return self.session.state

    @state.setter
    def state(self, value: Optional[GameState]) -> None:
        self.session.state = value

    @property
    def _strategy(self):
        return self.session.strategy

    @property
    def _ai_rng(self):
        return self.session.ai_rng

    @_ai_rng.setter
    def _ai_rng(self, value) -> None:
        self.session.ai_rng = value

    @property
    def _last_action(self) -> str:
        return self.session.last_action

    @_last_action.setter
    def _last_action(self, value: str) -> None:
        self.session.last_action = value

    @property
    def _game_saved(self) -> bool:
        return self.session.game_saved

    @_game_saved.setter
    def _game_saved(self, value: bool) -> None:
        self.session.game_saved = value

    @property
    def _displayed_table_actions(self) -> dict[int, tuple[str, Pattern | None]]:
        return self.session.displayed_table_actions

    @_displayed_table_actions.setter
    def _displayed_table_actions(self, value: dict[int, tuple[str, Pattern | None]]) -> None:
        self.session.displayed_table_actions = value

    @property
    def _last_display_turn(self) -> Optional[int]:
        return self.session.last_display_turn

    @_last_display_turn.setter
    def _last_display_turn(self, value: Optional[int]) -> None:
        self.session.last_display_turn = value

    def compose(self) -> ComposeResult:
        ai_label = f"AI·{self._strategy.name}"
        seats = self._visual_seats()
        yield Header()
        with Vertical(id="game-shell"):
            yield Static("status", id="status-bar")
            with Grid(id="table-layout"):
                yield OpponentWidget(seats["opposite"], SEAT_NAMES[seats["opposite"]], ai_label, id="opp-opposite", classes="around")
                yield OpponentWidget(seats["left"], SEAT_NAMES[seats["left"]], ai_label, id="opp-left", classes="around")
                yield TableWidget(id="table")
                yield OpponentWidget(seats["right"], SEAT_NAMES[seats["right"]], ai_label, id="opp-right", classes="around")
                yield Static("", classes="around")
                yield PlayerStatusWidget("", id="player-south", classes="around")
                yield Static("", classes="around")
            yield HandWidget("hand", id="my-hand")
            with Horizontal(id="round-actions"):
                yield Button(tr("S  智能理牌"), id="btn-organize-hand", disabled=True)
                yield Button(tr("K  锁定牌型"), id="btn-lock-hand", disabled=True)
                yield Button(tr("N  下一局"), id="btn-next-game", variant="success", disabled=True)
                yield Button(tr("返回大厅"), id="btn-game-back", variant="default")
            yield Static("ready", id="action-log")
        yield Footer()

    @property
    def _compact(self) -> bool:
        size = self.app.size
        return size.width < FULL_COLUMNS or size.height < FULL_LINES

    def on_resize(self, event: Resize) -> None:
        self.set_class(self._compact, "-compact")
        if self.session.state is not None:
            self._refresh_all()

    def on_mount(self) -> None:
        self.set_class(self._compact, "-compact")
        self.session.ensure_started()
        self._refresh_all()
        if self.session.is_next_game_pending():
            self._tribute_timer = self.set_timer(0.3, self._begin_next_game_tribute)
        else:
            self.set_timer(0.3, self._maybe_ai_turn)

    def _state(self) -> GameState:
        return self.session.display_state()

    def _visual_seats(self) -> dict[str, int]:
        """返回以当前玩家为底部视角的左右和对面座位。"""
        return self.session.visual_seats()

    def _refresh_all(self) -> None:
        s = self._state()
        tribute_pending = self.session.is_next_game_pending()
        seats = self._visual_seats()
        for p, wid in [
            (seats["left"], "opp-left"),
            (seats["opposite"], "opp-opposite"),
            (seats["right"], "opp-right"),
        ]:
            w = self.query_one(f"#{wid}", OpponentWidget)
            w.update_state(
                hand_size=len(s.hands[p]),
                finished=p in s.finish_order,
                is_turn=not tribute_pending and not s.finished and s.turn_index == p,
            )
        self.query_one("#player-south", PlayerStatusWidget).update_state(
            SEAT_NAMES[self.human],
            len(s.hands[self.human]),
            not tribute_pending and not s.finished and s.turn_index == self.human,
        )
        # 更新玩家手牌（在自己管理的状态 + 外部渲染）
        previous_cards = tuple(self._hand_cards)
        previous_indices = set(self._hand_selected_indices)
        cursor_card = (
            self._hand_cards[self._hand_cursor]
            if self._hand_cursor < len(self._hand_cards) else None
        )
        cursor_occurrence = (
            self._hand_cards[:self._hand_cursor + 1].count(cursor_card) - 1
            if cursor_card is not None else 0
        )
        base_cards = sort_cards_by_strength(s.hands[self.human], s.level)
        self._hand_organizer.sync(
            base_cards, s.wild_card, s.level, hand_id=self.session.game_id
        )
        arranged = not tribute_pending and not s.finished
        self._hand_cards = list(self._hand_organizer.cards) if arranged else base_cards
        self._hand_group_starts = (
            self._hand_organizer.group_starts if arranged else frozenset()
        )
        self._hand_selected_indices = remap_selected_indices(
            previous_cards, previous_indices, self._hand_cards
        )
        if cursor_card in self._hand_cards:
            matching = [
                index for index, card in enumerate(self._hand_cards) if card == cursor_card
            ]
            self._hand_cursor = matching[min(cursor_occurrence, len(matching) - 1)]
        else:
            self._hand_cursor = min(self._hand_cursor, max(0, len(self._hand_cards) - 1))
        self._do_render_hand()
        tbl = self.query_one("#table", TableWidget)
        # 提取对当前桌顶已过牌的玩家
        table_players = self._current_table_players()
        passed_players = self._locked_passed_players()
        seat_actions = self._table_display_actions(table_players, passed_players)
        tbl.update_table(
            s.table,
            table_players,
            passed=passed_players,
            seat_actions=seat_actions,
            tribute_notice=self.session.tribute_notice(),
            seat_rows=self._seat_rows(s, tribute_pending) if self._compact else None,
            result=self._result_text(s) if s.finished and not tribute_pending else "",
        )
        # 状态信息写入 screen title
        turn_name = SEAT_NAMES[s.turn_index]
        if self.session.is_next_game_pending():
            choice = self.session.pending_next_game_choice()
            if choice is None:
                self.sub_title = tr("新局手牌已发放 · 即将开始贡还牌")
            else:
                verb = tr("进贡") if choice.kind == "tribute" else tr("还贡")
                self.sub_title = tr("贡还牌阶段 · 请选择{verb}牌").format(verb=verb)
        elif s.finished:
            order_str = " > ".join(SEAT_NAMES[p] for p in s.finish_order)
            if s.match_finished and s.winner_team is not None:
                winner = tr("东西") if s.winner_team == 0 else tr("南北")
                self.sub_title = (
                    tr("比赛结束！本局级牌 {rank} · {winner}方获胜 · 名次：{order_str}").format(rank=_rank_value_label(s.level), winner=winner, order_str=order_str)
                )
            else:
                next_level = self._next_round_level(s)
                a_notice = ""
                if s.ruleset_version >= 3:
                    final_levels = s.team_levels_final or s.team_levels
                    for team, name in enumerate((tr("东西"), tr("南北"))):
                        if s.team_levels[team] == RANK_A:
                            failures = s.a_failure_counts[team] if final_levels[team] == RANK_A else 3
                            a_notice += tr(" · {name}队未过 A {failures}/3").format(name=name, failures=failures)
                self.sub_title = (
                    tr("本局结束！本局级牌 {rank} · 名次：{order_str} · 下一局级牌 {rank2}{a_notice} · 按 N 继续").format(rank=_rank_value_label(s.level), order_str=order_str, rank2=_rank_value_label(next_level), a_notice=a_notice)
                )
        elif s.turn_index == self.human:
            hand_size = len(s.hands[self.human])
            self.sub_title = tr("轮到你（{turn_name}）· {hand_size} 张").format(turn_name=turn_name, hand_size=hand_size)
        else:
            self.sub_title = tr("等待 {turn_name} 出牌中...").format(turn_name=turn_name)
        self._render_status()
        self._refresh_round_actions()
        self.query_one("#action-log", Static).update(escape(self._last_action))
        self._table_log.update(
            f"{self.session.round_index}{tribute_pending}{self.session.game_id}", s,
            f"size={self.app.size.width}x{self.app.size.height} round={self.session.round_index} level={s.level} "
            f"phase={'tribute' if tribute_pending else 'over' if s.finished else 'play'} turn={SEATS[s.turn_index]} "
            f"busy={int(self._ai_running or self._saving)} table={len(s.table)} "
            f"left={','.join(str(len(hand)) for hand in s.hands)} "
            f"selected={cards_code(self._hand_cards[i] for i in sorted(self._hand_selected_indices))}",
        )

    def _result_text(self, s: GameState) -> str:
        """What the round came to, on the empty table: places, levels, misses at A."""
        title = tr("本局结束")
        if s.match_finished and s.winner_team is not None:
            title = tr("比赛结束：{winner}方获胜").format(winner=tr("东西") if s.winner_team == 0 else tr("南北"))
        lines = [f"[bold #ffd978]{title[:1].upper()}{title[1:]}[/bold #ffd978]", ""]
        order = [*s.finish_order, *(seat for seat in range(4) if seat not in s.finish_order)]
        for place, seat in zip((tr("上游"), tr("二游"), tr("三游"), tr("下游")), order):
            role = tr("你") if seat == self.human else tr("队友") if seat % 2 == self.human % 2 else tr("对手")
            lines.append(f"  [#9fb7a6]{_padded(place, 6)}[/]{_padded(SEAT_NAMES[seat], 6)}[dim]{role}[/dim]")
        if not s.match_finished:
            final = s.team_levels_final or s.team_levels
            for team, name in enumerate((tr("东西"), tr("南北"))):
                before, after = s.team_levels[team], final[team]
                note = ""
                if after > before:
                    note = tr("{team}方升级至 {rank}").format(team=name, rank=_rank_value_label(after))
                elif before == RANK_A and s.ruleset_version >= 3:
                    misses = s.a_failure_counts[team] if after == RANK_A else 3
                    note = tr("{name}队未过 A {failures}/3").format(name=name, failures=misses)
                    if after < before:
                        note += "; " + tr("{team}方退回 {rank}").format(team=name, rank=_rank_value_label(after))
                if note:
                    lines.append(note)
        return "\n".join(lines)

    def _seat_rows(self, s: GameState, tribute_pending: bool) -> dict[int, tuple[str, str, int, bool]]:
        partner = self._visual_seats()["opposite"]
        return {
            seat: (
                SEAT_NAMES[seat],
                tr("你") if seat == self.human else tr("队友") if seat == partner else tr("对手"),
                0 if seat in s.finish_order else len(s.hands[seat]),
                not tribute_pending and not s.finished and s.turn_index == seat,
            )
            for seat in range(4)
        }

    def _render_status(self) -> None:
        s = self._state()
        wild = _tui_card(s.wild_card, wild=True) if s.wild_card is not None else tr("无")
        leader = (
            SEAT_NAMES[s.leader]
            if not self.session.is_next_game_pending() and s.leader is not None
            else "-"
        )
        table_players = self._current_table_players()
        top_player = SEAT_NAMES[table_players[-1]] if s.table and table_players else "-"
        finished = " > ".join(SEAT_NAMES[p] for p in s.finish_order) or "-"
        levels = self._visible_team_levels(s)
        if self.session.is_next_game_pending():
            current = tr("贡还牌阶段")
        elif s.finished:
            current = "-" if english() else tr("比赛结束") if s.match_finished else tr("本局结束")
        else:
            current = tr("{seat}家").format(seat=SEAT_NAMES[s.turn_index])
        round_index = self.session.round_index + int(self.session.is_next_game_pending())
        if self.session.is_next_game_pending():
            phase = tr("发牌中")
        elif s.finished:
            phase = tr("比赛结束") if s.match_finished else tr("本局结束")
        elif any(isinstance(event, (TurnPlayed, Pass)) for event in s.history):
            phase = tr("进行中")
        else:
            phase = tr("本局开始")
        text = (
            tr("[bold #ffd978]第 {round_index} 局 · {phase} · 本局级牌 {rank}[/bold #ffd978]   [bold #ffd978]逢人配[/bold #ffd978] {wild}   [bold #ffd978]当前[/bold #ffd978] {current}   [bold #ffd978]AI[/bold #ffd978] {name}\n先手 {leader}家 · 最大 {top_player}家 · 队伍级数 东西:{levels0} 南北:{levels1} · 名次 {finished}").format(round_index=round_index, phase=phase, rank=_rank_value_label(s.level), wild=wild, current=current, name=self._strategy.name, leader=leader, top_player=top_player, levels0=_rank_value_label(levels[0]), levels1=_rank_value_label(levels[1]), finished=finished)
        )
        if s.finished:
            if s.match_finished and s.winner_team is not None:
                winner = tr("东西") if s.winner_team == 0 else tr("南北")
                text += tr(" · 比赛结束：{winner}方获胜").format(winner=winner)
            else:
                text += tr(" · 下一局级牌 {rank}").format(rank=_rank_value_label(self._next_round_level(s)))
        self.query_one("#status-bar", Static).update(text)

    def _do_render_hand(self) -> None:
        self._card_places = []
        if not self._hand_cards:
            partner_cards = self.session.visible_partner_hand()
            if partner_cards:
                cards = sort_cards_by_strength(partner_cards, self._state().level)
                max_width = self._hand_row_width()
                partner_rows: list[str] = []
                partner_row: list[str] = []
                row_width = 0
                for card in cards:
                    part = _tui_card(card, wild=card == self._state().wild_card)
                    width = cell_len(Text.from_markup(part).plain)
                    if partner_row and row_width + 1 + width > max_width:
                        partner_rows.append(" ".join(partner_row))
                        partner_row = []
                        row_width = 0
                    partner_row.append(part)
                    row_width += width + (1 if len(partner_row) > 1 else 0)
                if partner_row:
                    partner_rows.append(" ".join(partner_row))
                self.query_one("#my-hand", Static).update(
                    tr("[bold #d6b35a]对家剩余手牌 · {n_cards} 张[/bold #d6b35a]\n").format(n_cards=len(cards))
                    + "\n".join(partner_rows)
                )
                return
            self.query_one("#my-hand", Static).update(
                tr("[bold #d6b35a]你的手牌[/bold #d6b35a]\n[dim]本局已结束，点击“下一局”继续。[/dim]")
            )
            return
        parts: list[str] = []
        for i, c in enumerate(self._hand_cards):
            selected = i in self._hand_selected_indices
            cursor = i == self._hand_cursor
            wild = c == self._state().wild_card
            parts.append(_tui_card(c, selected=selected, cursor=cursor, wild=wild))

        def visible_width(markup: str) -> int:
            return cell_len(Text.from_markup(markup).plain)

        groups = self._hand_organizer.display_groups if not self.session.is_next_game_pending() else ()
        segments: list[str] = []
        gap = 2 if self._compact else 4
        if groups:
            position = 0
            for group in groups:
                group_parts = parts[position:position + len(group.cards)]
                position += len(group.cards)
                prefix = "[bold #ffd978]🔒[/bold #ffd978]" if group.locked else ""
                segment = prefix + "".join(group_parts)
                if visible_width(segment) <= self._hand_row_width():
                    segments.append(segment)
                    continue
                # Keep each card intact if a large stack needs another row.
                chunk = prefix
                for part in group_parts:
                    joined = chunk + part
                    if chunk and visible_width(joined) > self._hand_row_width():
                        segments.append(chunk)
                        chunk = part
                    else:
                        chunk = joined
                if chunk:
                    segments.append(chunk)
        else:
            segments = parts
        rows: list[str] = []
        row: list[str] = []
        row_width = 0
        max_width = self._hand_row_width()
        for segment in segments:
            part_width = visible_width(segment)
            if row and row_width + gap + part_width > max_width:
                rows.append((" " * gap).join(row))
                row = []
                row_width = 0
            row.append(segment)
            row_width += part_width + (gap if len(row) > 1 else 0)
        if row:
            rows.append((" " * gap).join(row))
        selected_count = len(self._hand_selected_indices)
        cursor_pos = self._hand_cursor + 1 if self._hand_cards else 0
        organize_status = (
            tr(" · 理牌 {status}").format(status=self._hand_organizer.status)
            if self._hand_organizer.status
            and not self.session.is_next_game_pending()
            and not self._state().finished else ""
        )
        narrow = self._hand_row_width() < 90
        guide = (
            tr("←→光标 · 空格选牌 · G整组 · K锁牌 · S理牌 · 回车出牌") if narrow else
            tr("←→光标 · 空格选牌 · G整组选牌 · K锁/解锁 · S换理牌 · 回车出牌")
        )
        header = (
            tr("[bold #d6b35a]你的手牌[/bold #d6b35a]  [#cdd7c8]光标 {cursor_pos}/{n_hand_cards} · 已选 {selected_count} 张{organize_status}[/#cdd7c8]\n[dim]{guide}[/dim]").format(cursor_pos=cursor_pos, n_hand_cards=len(self._hand_cards), selected_count=selected_count, organize_status=organize_status, guide=guide)
        )
        if self._compact and self.app.size.height < 28:
            header = header.split("\n")[0]
        self._card_places = self._places(rows, parts, header.count("\n") + 1)
        self.query_one("#my-hand", Static).update(f"{header}\n" + "\n".join(rows))

    @staticmethod
    def _places(rows: list[str], parts: list[str], top: int) -> list[tuple[int, int, int]]:
        """Find the cards again in the finished rows, which hold them in the order of the hand."""
        places: list[tuple[int, int, int]] = []
        for number, markup in enumerate(rows):
            text = Text.from_markup(markup).plain
            at = 0
            while len(places) < len(parts):
                part = Text.from_markup(parts[len(places)]).plain
                found = text.find(part, at)
                if found < 0:
                    break
                places.append((top + number, cell_len(text[:found]), cell_len(part)))
                at = found + len(part)
        return places

    def on_hand_widget_card_clicked(self, event: HandWidget.CardClicked) -> None:
        for index, (row, left, width) in enumerate(self._card_places):
            if row == event.y and left <= event.x < left + width:
                self._hand_cursor = index
                self.action_toggle_select()
                return

    def _hand_row_width(self) -> int:
        """Leave room for the hand border and padding in narrow terminals."""
        size = getattr(self.app, "size", None)
        width = size.width if size is not None else RECOMMENDED_COLUMNS
        return max(40, width - (4 if self._compact else 10))

    def _refresh_round_actions(self) -> None:
        s = self._state()
        next_button = self.query_one("#btn-next-game", Button)
        organize_button = self.query_one("#btn-organize-hand", Button)
        lock_button = self.query_one("#btn-lock-hand", Button)
        back_button = self.query_one("#btn-game-back", Button)
        tribute_pending = self.session.is_next_game_pending()
        back_button.disabled = self._ai_running or self._saving
        next_button.disabled = self._saving or tribute_pending or not s.finished or s.match_finished
        organize_button.disabled = (
            tribute_pending or s.finished or not s.hands[self.human]
            or not self._hand_organizer.available
        )
        lock_action = self._hand_organizer.lock_action(self._lock_indices())
        lock_button.label = tr("K  解除锁定") if lock_action == "unlock" else tr("K  锁定牌型")
        lock_button.disabled = tribute_pending or s.finished or lock_action is None
        if tribute_pending:
            next_button.label = tr("已发牌")
        elif s.finished and s.match_finished:
            next_button.label = tr("比赛已结束")
        elif s.finished:
            next_button.label = tr("N  下一局 · 级牌 {rank}").format(rank=_rank_value_label(self._next_round_level(s)))
        else:
            next_button.label = tr("N  下一局")

    def _next_round_level(self, state: GameState) -> int:
        return self.session.next_round_level(state)

    def _next_round_first_player(self, state: GameState) -> int:
        return self._next_round_first_player_for_hands(state, state.hands)

    def _next_round_first_player_for_hands(
        self,
        state: GameState,
        hands: list[list[Card]],
    ) -> int:
        if not state.finish_order:
            return self.human
        next_level = self._next_round_level(state)
        result = apply_tribute_flow(
            list(state.finish_order),
            [list(hand) for hand in hands],
            level=next_level,
            wild_card=_wild_card_from_hands(next_level, hands),
        )
        return result.first_player

    def _next_round_team_levels(self, state: GameState) -> list[int]:
        return self.session.next_round_team_levels(state)

    def _visible_team_levels(self, state: GameState) -> list[int]:
        del state
        return self.session.visible_team_levels()

    def _last_player_of(self, p: Pattern) -> int:
        return self.session.last_player_of(p)

    def _current_table_players(self) -> List[int]:
        """返回当前桌面每手牌对应的玩家，顺序与 `state.table` 一致。"""
        return self.session.current_table_players()

    def _current_trick_actions(self) -> List[TurnPlayed | Pass]:
        """从事件历史尾部提取当前 trick 的出牌/过牌事件。"""
        return current_trick_actions(self._state())

    def _locked_passed_players(self) -> List[int]:
        """提取对当前桌顶已过牌的玩家，按过牌发生顺序。"""
        return self.session.locked_passed_players()

    def _table_display_actions(
        self,
        table_players: List[int],
        passed_players: List[int],
    ) -> dict[int, tuple[str, Pattern | None]]:
        """按座位保留出牌区显示，只在轮到该座位时清理其上一手。"""
        del table_players, passed_players
        return self.session.table_display_actions()

    def action_cursor_left(self) -> None:
        if not self._hand_cards:
            return
        self._hand_cursor = (self._hand_cursor - 1) % len(self._hand_cards)
        self._do_render_hand()
        self._refresh_round_actions()

    def action_cursor_right(self) -> None:
        if not self._hand_cards:
            return
        self._hand_cursor = (self._hand_cursor + 1) % len(self._hand_cards)
        self._do_render_hand()
        self._refresh_round_actions()

    def action_cursor_up(self) -> None:
        self._move_cursor_row(-1)

    def action_cursor_down(self) -> None:
        self._move_cursor_row(1)

    def _move_cursor_row(self, step: int) -> None:
        """The nearest card in the next row; at the last row on to the first."""
        if self._hand_cursor >= len(self._card_places):
            return
        row, left, width = self._card_places[self._hand_cursor]
        rows = sorted({place[0] for place in self._card_places})
        goal = rows[(rows.index(row) + step) % len(rows)]
        middle = left + width / 2
        self._hand_cursor = min(
            (index for index, place in enumerate(self._card_places) if place[0] == goal),
            key=lambda index: abs(self._card_places[index][1] + self._card_places[index][2] / 2 - middle),
        )
        self._do_render_hand()
        self._refresh_round_actions()

    def action_toggle_select(self) -> None:
        if not self._hand_cards:
            return
        self.session.reset_hint_cycle()
        if self._hand_cursor in self._hand_selected_indices:
            self._hand_selected_indices.discard(self._hand_cursor)
        else:
            self._hand_selected_indices.add(self._hand_cursor)
        self._do_render_hand()
        self._refresh_round_actions()

    def action_play(self) -> None:
        s = self._state()
        if (
            self._ai_running or self._saving or self._failed_turn is not None
            or self.session.is_next_game_pending()
            or s.finished
            or s.turn_index != self.human
        ):
            return
        sel = [
            self._hand_cards[i]
            for i in sorted(self._hand_selected_indices)
            if i < len(self._hand_cards)
        ]
        result = self.session.play_human_cards(sel)
        if result.ok:
            self._hand_selected_indices.clear()
            self._refresh_all()
            self.set_timer(0.3, self._maybe_ai_turn)
        else:
            self.sub_title = result.message
            self._refresh_all()

    def action_pass(self) -> None:
        s = self._state()
        if (
            self._ai_running or self._saving or self._failed_turn is not None
            or self.session.is_next_game_pending()
            or s.finished
            or s.turn_index != self.human
        ):
            return
        result = self.session.pass_human()
        if result.ok:
            self._refresh_all()
            self.set_timer(0.3, self._maybe_ai_turn)
        else:
            self.sub_title = result.message
            self._refresh_all()

    def action_hint(self) -> None:
        s = self._state()
        if (
            self._ai_running or self._saving or self._failed_turn is not None
            or self.session.is_next_game_pending()
            or s.finished
            or s.turn_index != self.human
        ):
            return
        result = self.session.hint_for_human()
        self._hand_selected_indices = card_indices_for_selection(
            self._hand_cards,
            result.suggested_cards,
        )
        self.sub_title = result.message
        self._refresh_all()
        log.debug("hint %s", cards_code(result.suggested_cards))

    def action_organize_hand(self) -> None:
        s = self._state()
        if self.session.is_next_game_pending() or s.finished or not s.hands[self.human]:
            return
        if self._hand_organizer.advance():
            self._refresh_all()

    def action_reset_organize(self) -> None:
        s = self._state()
        if self.session.is_next_game_pending() or s.finished:
            return
        self._hand_organizer.reset()
        self._refresh_all()

    def action_select_group(self) -> None:
        s = self._state()
        if self.session.is_next_game_pending() or s.finished:
            return
        result = self._hand_organizer.playable_group_at(self._hand_cursor)
        if result is None:
            return
        start, end, _ = result
        indices = set(range(start, end))
        self._hand_selected_indices = (
            set() if self._hand_selected_indices == indices else indices
        )
        self.session.reset_hint_cycle()
        self._do_render_hand()
        self._refresh_round_actions()

    def _lock_indices(self) -> set[int]:
        if self._hand_selected_indices:
            return set(self._hand_selected_indices)
        group = self._hand_organizer.playable_group_at(self._hand_cursor)
        if group is not None and group[2].locked:
            return set(range(group[0], group[1]))
        return set()

    def action_toggle_lock(self) -> None:
        s = self._state()
        if self.session.is_next_game_pending() or s.finished:
            return
        if self._hand_organizer.toggle_lock(self._lock_indices()):
            self._hand_selected_indices.clear()
            self.session.reset_hint_cycle()
            self._refresh_all()

    def action_next_game(self) -> None:
        if self._ai_running or self._saving or self._leave_requested or self.session.is_next_game_pending():
            return
        prepared = self.session.prepare_next_game()
        if not prepared.ok:
            self._refresh_all()
            return
        self._hand_selected_indices.clear()
        self._hand_cursor = 0
        self._refresh_all()
        self._tribute_timer = self.set_timer(0.5, self._begin_next_game_tribute)

    def _begin_next_game_tribute(self) -> None:
        if self._tribute_timer is not None:
            self._tribute_timer.stop()
            self._tribute_timer = None
        if self._saving:
            return
        if not self.session.is_next_game_pending():
            return
        started = self.session.begin_next_game_tribute()
        if not started.ok:
            self._refresh_all()
            return
        self._refresh_all()
        if self.session.pending_next_game_choice() is not None:
            self.call_after_refresh(self._show_tribute_choice)
            return
        self._finish_next_game(None)

    def _show_tribute_choice(self) -> None:
        choice = self.session.pending_next_game_choice()
        if choice is None:
            return
        from .confirm import TributeChoiceModal

        self.app.push_screen(
            TributeChoiceModal(choice.kind, choice.cards),
            self._finish_next_game,
        )

    def _finish_next_game(self, selected_card: Card | None) -> None:
        if self._saving:
            return
        if selected_card is None and self.session.pending_next_game_choice() is not None:
            self.session.cancel_next_game()
            self._refresh_all()
            return
        result = self.session.finalize_next_game(selected_card)
        if not result.ok:
            self._refresh_all()
            return
        self._hand_selected_indices.clear()
        self._hand_cursor = 0
        self._refresh_all()
        self.set_timer(0.3, self._maybe_ai_turn)

    def action_rules(self) -> None:
        from .rule import RuleScreen

        self.app.push_screen(RuleScreen())

    def action_back(self) -> None:
        self.request_leave()

    def request_leave(self, *, quit_app: bool = False) -> None:
        self._leave_requested = True
        self._quit_after_save = self._quit_after_save or quit_app
        if self._ai_running or self._saving:
            return
        if self._tribute_timer is not None:
            self._tribute_timer.stop()
        self._saving = True
        self._refresh_all()
        self._save_then_leave()

    @work(thread=True, exclusive=True, group="leave-save")
    def _save_then_leave(self) -> None:
        try:
            self.session.save_current()
        except SaveConflictError as exc:
            self.app.call_from_thread(self._leave_conflict, exc)
            return
        except Exception as exc:
            self.app.call_from_thread(self._leave_failed, exc)
            return
        self.app.call_from_thread(self._finish_leave)

    def _leave_conflict(self, error: SaveConflictError) -> None:
        from .error import ErrorModal

        self.app.push_screen(
            ErrorModal(tr("{error}\n可在“继续上次的牌局”中恢复副本。").format(error=error), title=tr("进度已另存")),
            lambda _: self._finish_leave(),
        )

    def _finish_leave(self) -> None:
        self._saving = False
        self._leave_requested = False
        if self._quit_after_save:
            self.app.exit()
        else:
            self.app.pop_screen()

    def _leave_failed(self, error: Exception) -> None:
        self._saving = False
        self._leave_requested = False
        self._quit_after_save = False
        self._failed_turn = TurnResult(error=error, stage="storage")
        self._last_action = tr("保存失败：{error}；按 R 重试或 Esc 返回").format(error=error)
        self._refresh_all()
        from .error import ErrorModal

        self.app.push_screen(ErrorModal(str(error), title=tr("保存失败")))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-organize-hand":
            self.action_organize_hand()
            event.stop()
        elif event.button.id == "btn-lock-hand":
            self.action_toggle_lock()
            event.stop()
        elif event.button.id == "btn-next-game":
            self.action_next_game()
            event.stop()
        elif event.button.id == "btn-game-back":
            self.action_back()
            event.stop()

    def _maybe_ai_turn(self) -> None:
        if not self.is_mounted or not self.query("#my-hand"):
            return
        if self._failed_turn is not None:
            return
        if self._ai_running or self._saving or self._leave_requested or self.session.is_next_game_pending():
            return
        s = self._state()
        if s.finished:
            self._refresh_all()
            self.session.save_finished_if_needed()
            return
        if s.turn_index == self.human:
            return
        self._ai_running = True
        self._refresh_all()
        self._run_ai_worker()

    @work(thread=True, exclusive=True, group="ai-turns")
    def _run_ai_worker(self, save_only: bool = False) -> None:
        result = run_turn(self.session, save_only=save_only)
        self.app.call_from_thread(self._finish_ai_turn, result)

    def _finish_ai_turn(self, result: TurnResult) -> None:
        self._ai_running = False
        # Worker completion can race with screen teardown. The committed
        # session result remains available; detached controls must not refresh.
        if not self.is_mounted or not self.query("#my-hand"):
            return
        self._failed_turn = result if result.error is not None else None
        if result.error is not None:
            self._last_action = tr("后台操作失败：{error}；按 R 重试或 Esc 返回").format(error=result.error)
        elif result.messages:
            self._last_action = tr("；").join(result.messages)
        self._refresh_all()
        state = self._state()
        if self._leave_requested:
            self.request_leave()
        elif not state.finished and state.turn_index != self.human and result.error is None:
            self.set_timer(0.1, self._maybe_ai_turn)

    def action_retry_background(self) -> None:
        if self._ai_running or self._saving or self._failed_turn is None:
            return
        save_only = self._failed_turn.stage == "storage"
        self._failed_turn = None
        self._ai_running = True
        self._refresh_all()
        self._run_ai_worker(save_only)

    def _describe_ai_action(self, state: GameState, player: int, history_len_before: int) -> str:
        del state
        return self.session.describe_player_action(player, history_len_before)

    def _save_game_result(self) -> None:
        """保存游戏结果（历史和统计）。"""
        self.session.save_finished_if_needed()
        if self._last_action.startswith(tr("保存失败：")):
            self.sub_title = self._last_action

    def on_unmount(self) -> None:
        if self._tribute_timer is not None:
            self._tribute_timer.stop()
            self._tribute_timer = None
