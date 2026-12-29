"""Frontend-neutral text for event-backed game replay."""
from __future__ import annotations

from ..engine.events import (
    Claim,
    Drift,
    Event,
    GameOver,
    LevelUp,
    Pass,
    ShuffleDeal,
    TributeResisted,
    TributeReturned,
    TributeSent,
    TurnPlayed,
)
from ..engine.replay import replay_event_states
from ..engine.state import CURRENT_RULESET_VERSION, SEAT_NAMES, GameState, IllegalPlayError
from .formatting import card_label, pattern_type_label, rank_value_label
from ..lang import tr


class ReplayCursor:
    """Validated replay timeline with O(1) state lookup while navigating."""

    def __init__(
        self, events: list[Event], *, ruleset_version: int = CURRENT_RULESET_VERSION
    ) -> None:
        self.events = tuple(events)
        self.states = replay_event_states(self.events, ruleset_version=ruleset_version)
        self.index = len(self.events) - 1

    @property
    def state(self) -> GameState:
        return self.states[self.index]

    def set_index(self, index: int) -> int:
        self.index = max(0, min(index, len(self.events) - 1))
        return self.index


def prepare_replay(history: dict | None) -> tuple[dict, ReplayCursor]:
    """Read/validate in a worker; navigation receives an already built timeline."""
    if history is None or not history.get("events"):
        raise ValueError(tr("这局历史记录无法读取。"))
    try:
        cursor = ReplayCursor(list(history["events"]), ruleset_version=history.get("ruleset_version", 1))
    except (IllegalPlayError, ValueError) as exc:
        raise ValueError("history event stream cannot be replayed") from exc
    return history, cursor


def replay_event_text(event: Event) -> str:
    """Format one persisted event for a compact replay timeline."""
    if isinstance(event, ShuffleDeal):
        return tr("发牌 · 级牌 {rank} · {seat}家先手").format(rank=rank_value_label(event.level), seat=SEAT_NAMES[event.first_player])
    if isinstance(event, TurnPlayed):
        cards = " ".join(card_label(card, include_symbol=False) for card in event.pattern.cards)
        return tr("{seat}家出 {kind} · {cards}").format(seat=SEAT_NAMES[event.player], kind=pattern_type_label(event.pattern.type), cards=cards)
    if isinstance(event, Pass):
        return tr("{seat}家过牌").format(seat=SEAT_NAMES[event.player])
    if isinstance(event, Claim):
        return tr("{seat}家报 {count} 张").format(seat=SEAT_NAMES[event.player], count=event.count)
    if isinstance(event, TributeSent):
        return tr("{seat}家进贡 {card} 给 {seat2}家").format(seat=SEAT_NAMES[event.from_player], card=card_label(event.card), seat2=SEAT_NAMES[event.to_player])
    if isinstance(event, TributeReturned):
        return tr("{seat}家还贡 {card} 给 {seat2}家").format(seat=SEAT_NAMES[event.from_player], card=card_label(event.card), seat2=SEAT_NAMES[event.to_player])
    if isinstance(event, TributeResisted):
        return tr("{seat}家抗贡").format(seat=SEAT_NAMES[event.player])
    if isinstance(event, Drift):
        return tr("{seat}家漂牌").format(seat=SEAT_NAMES[event.player])
    if isinstance(event, LevelUp):
        team = tr("东西") if event.team == 0 else tr("南北")
        if event.delta < 0:
            return tr("{team}方退回 {rank}").format(team=team, rank=rank_value_label(event.new_level))
        if event.delta == 0:
            return tr("{team}方级牌保持 {rank}").format(team=team, rank=rank_value_label(event.new_level))
        return tr("{team}方升级至 {rank}").format(team=team, rank=rank_value_label(event.new_level))
    if isinstance(event, GameOver):
        order = " > ".join(SEAT_NAMES[player] for player in event.finish_order)
        return tr("本局结束 · {order}").format(order=order)
    return type(event).__name__


def replay_state_text(state: GameState) -> str:
    """Summarize the state reconstructed at the current replay event."""
    hands = " / ".join(
        f"{SEAT_NAMES[player]} {len(hand)}" for player, hand in enumerate(state.hands)
    )
    table = "--"
    if state.table:
        top = state.table[-1]
        cards = " ".join(card_label(card, include_symbol=False) for card in top.cards)
        table = f"{pattern_type_label(top.type)} · {cards}"
    finish = " > ".join(SEAT_NAMES[player] for player in state.finish_order) or "--"
    result = tr("本局进行中")
    if state.finished:
        result = tr("比赛结束") if state.match_finished else tr("本局结束")
    result = result[:1].upper() + result[1:]
    return (
        tr("{result} · 当前 {seat}家 · 桌面 {table} · 手牌 {hands} · 名次 {finish}").format(result=result, seat=SEAT_NAMES[state.turn_index], table=table, hands=hands, finish=finish)
    )


__all__ = ["ReplayCursor", "replay_event_text", "replay_state_text"]
