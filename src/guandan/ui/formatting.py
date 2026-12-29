"""Display helpers shared by GUI/TUI-adjacent controllers."""
from __future__ import annotations

from collections.abc import Sequence

from ..engine.card import Card, Suit
from ..engine.hand import Pattern, PatternType, comparison_rank
from ..lang import english, tr


def rank_label(card: Card) -> str:
    return rank_value_label(card.rank)


def rank_value_label(rank: int) -> str:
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


def suit_short_label(suit: Suit) -> str:
    return {
        Suit.HEARTS: tr("红"),
        Suit.DIAMONDS: tr("方"),
        Suit.SPADES: tr("黑"),
        Suit.CLUBS: tr("梅"),
        Suit.BIG_JOKER: tr("大"),
        Suit.SMALL_JOKER: tr("小"),
    }[suit]


def suit_symbol_plain(suit: Suit) -> str:
    return {
        Suit.HEARTS: "♥",
        Suit.DIAMONDS: "♦",
        Suit.SPADES: "♠",
        Suit.CLUBS: "♣",
        Suit.BIG_JOKER: "JOKER",
        Suit.SMALL_JOKER: "joker",
    }[suit]


def card_label(card: Card, *, include_symbol: bool = True) -> str:
    if card.is_big_joker:
        return tr("大王")
    if card.is_small_joker:
        return tr("小王")
    if include_symbol or english():  # in English the symbol is all there is
        return f"{suit_short_label(card.suit)}{rank_label(card)}{suit_symbol_plain(card.suit)}"
    return f"{suit_short_label(card.suit)}{rank_label(card)}"


def cards_text(cards: Sequence[Card]) -> str:
    return " ".join(card_label(card, include_symbol=False) for card in cards)


def pattern_type_label(pattern_type: PatternType) -> str:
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


def pattern_summary(pattern: Pattern, level: int) -> str:
    base_rank = rank_value_label(pattern.rank)
    effective = comparison_rank(pattern, level)
    rank_text = tr("{base_rank}(级牌)").format(base_rank=base_rank) if effective != pattern.rank else base_rank
    return (
        tr("{kind} · 主牌 {rank_text} · 张数 {n_cards} · [{cards}]").format(kind=pattern_type_label(pattern.type), rank_text=rank_text, n_cards=len(pattern.cards), cards=cards_text(pattern.cards))
    )


def play_rejection_message(
    selected: Sequence[Card],
    pattern: Pattern,
    table_top: Pattern,
    level: int,
) -> str:
    return (
        tr("不能压过桌面：你选 [{cards}]，识别为 {summary}；桌面最大为 {summary2}；当前级牌 {rank} 参与单/对/三/三带二/炸弹点数比较").format(cards=cards_text(selected), summary=pattern_summary(pattern, level), summary2=pattern_summary(table_top, level), rank=rank_value_label(level))
    )

