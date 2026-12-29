"""The session log. LOG_LEVEL=info writes the rounds and every play to standard error,
LOG_LEVEL=debug also the deals and what the table looks like after each step:

    LOG_LEVEL=debug guandan 2>guandan.log

Without the variable, or when standard error is the terminal the game draws on, nothing is written.
Cards are rank and suit (10H, AS), BJ and SJ are the Jokers; seats are E, S, W, N."""
from __future__ import annotations

import logging
import os
import sys

from .engine.events import Event, GameOver, Pass, ShuffleDeal, TributeResisted, TributeReturned, TributeSent, TurnPlayed
from .engine.state import GameState

log = logging.getLogger("guandan")
SEATS = "ESWN"


def start_log(version: str, language: str) -> None:
    level = {"debug": logging.DEBUG, "info": logging.INFO, "warn": logging.WARNING, "warning": logging.WARNING,
             "error": logging.ERROR}.get(os.environ.get("LOG_LEVEL", "").strip().lower())
    log.propagate = False
    if level is None or sys.stderr is None or sys.stderr.isatty():
        log.addHandler(logging.NullHandler())
        log.setLevel(logging.CRITICAL + 1)
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(relativeCreated)d %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(level)
    log.info("start version=%s language=%s", version, language)


def cards_code(cards) -> str:
    return ",".join(card.compact for card in cards) or "-"


def event_line(event: Event) -> str:
    if isinstance(event, ShuffleDeal):
        return f"deal level={event.level} leads={SEATS[event.first_player]}"
    if isinstance(event, TurnPlayed):
        return (f"play {SEATS[event.player]} {event.pattern.type.value} rank={event.pattern.rank} "
                f"cards={cards_code(event.pattern.cards)} left={event.hand_remaining}")
    if isinstance(event, Pass):
        return f"pass {SEATS[event.player]}"
    if isinstance(event, (TributeSent, TributeReturned)):
        kind = "tribute" if isinstance(event, TributeSent) else "return"
        return f"{kind} {SEATS[event.from_player]} to={SEATS[event.to_player]} card={event.card.compact}"
    if isinstance(event, TributeResisted):
        return f"no-tribute {SEATS[event.player]}"
    if isinstance(event, GameOver):
        return f"round-over order={''.join(SEATS[p] for p in event.finish_order)} levels={event.team_levels[0]},{event.team_levels[1]}"
    return ""


class TableLog:
    """Writes what is new at the table each time the screen is refreshed."""

    def __init__(self) -> None:
        self._round = ""
        self._written = 0

    def update(self, game_id: str, state: GameState, line: str) -> None:
        if not log.isEnabledFor(logging.INFO):
            return
        if game_id != self._round:
            self._round, self._written = game_id, 0
            log.debug("hands %s", " ".join(f"{SEATS[p]}={cards_code(hand)}" for p, hand in enumerate(state.hands)))
        for event in state.history[self._written:]:
            if text := event_line(event):
                log.info("%s", text)
        self._written = len(state.history)
        log.debug("state %s", line)
