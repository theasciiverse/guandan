"""A referee who reads the game's log (LOG_LEVEL=debug) and checks every deal, tribute,
play, pass and result against the rules, written from their description and without any
code of the game. Used by play-check.py; to check the computer players without a screen:

    PYTHONPATH=src python asciiverse/referee.py --rounds 20          (levels 1 to 3)
    PYTHONPATH=src python asciiverse/referee.py --rounds 1 --deep    (4 and 5, which think for seconds)
"""
import collections
import itertools
import re
import sys

ORDER = "ENWS"  # who plays after whom
RANKS = {**{str(n): n for n in range(2, 11)}, "J": 11, "Q": 12, "K": 13, "A": 14}
BOMBS = ("bomb", "straight_flush", "four_jokers")


def parse(code):
    return [] if code == "-" else [("joker", {"SJ": 100, "BJ": 101}[c]) if c in ("SJ", "BJ") else (c[-1], RANKS[c[:-1]])
                                   for c in code.split(",")]


def natural(cards):
    """What these cards are, with nothing wild: a set of (kind, rank)."""
    ranks = sorted(rank for _, rank in cards)
    count = collections.Counter(ranks)
    size, groups = len(cards), sorted(count.values())
    if ranks == [100, 100, 101, 101]:
        return {("four_jokers", 101)}
    if size == 1:
        return {("single", ranks[0])}
    if len(count) == 1:
        if size <= 3 and ranks[0] < 100 or size == 2:
            return {({2: "pair", 3: "triple"}[size], ranks[0])}
        return {("bomb", ranks[0])} if size >= 4 and ranks[0] < 100 else set()
    if size == 5 and groups == [2, 3]:
        three = next(rank for rank, n in count.items() if n == 3)
        return {("triple_pair", three)} if three < 100 else set()
    if ranks[-1] >= 100:
        return set()
    found = set()
    for kind, each, long in (("straight", 1, 5), ("pair_sequence", 2, 3), ("triple_sequence", 3, 2)):
        if size == each * long and set(groups) == {each}:
            for low in ({14: 1}, {}):
                row = sorted(low.get(rank, rank) for rank in count)
                if row == list(range(row[0], row[0] + long)):
                    flush = kind == "straight" and len({suit for suit, _ in cards}) == 1
                    found.add((kind, row[-1]))
                    if flush:  # this game lets a player call it a plain straight, too
                        found.add(("straight_flush", row[-1]))
    return found


def readings(cards, level):
    fixed = [card for card in cards if card != ("H", level)]
    wild = len(cards) - len(fixed)
    if wild and len(cards) == 1:
        return {("single", level)}
    if wild and not fixed:
        return {("pair", level)}
    deck = [(suit, rank) for suit in "HDSC" for rank in range(2, 15)]
    return set().union(*(natural(fixed + list(other)) for other in itertools.combinations_with_replacement(deck, wild)))


def strength(kind, rank, size, level):
    """Bigger beats smaller, within a kind of the same size or between bombs."""
    if kind not in ("straight", "pair_sequence", "triple_sequence", "straight_flush") and rank == level:
        rank = 14.5
    if kind == "four_jokers":
        return (99, 0)
    if kind == "straight_flush":
        return (5.5, rank)
    return (size if kind == "bomb" else 0, rank)


def after(seat, out):
    while True:
        seat = ORDER[(ORDER.index(seat) + 1) % 4]
        if seat not in out:
            return seat


def partner(seat):
    return {"E": "W", "W": "E", "N": "S", "S": "N"}[seat]


class Referee:
    def __init__(self):
        self.rounds = 0
        self.kinds = collections.Counter()
        self.hands, self.last_order, self.levels, self.misses, self.over = None, "", [2, 2], [0, 0], True

    def check(self, true, why):
        assert true, f"round {self.rounds + 1}: {why}: {self.line}"

    def read(self, lines):
        for line in lines:
            self.line = line
            what, _, rest = line.partition(" ")
            handler = getattr(self, "on_" + what.replace("-", "_"), None)
            if handler:
                handler(rest, dict(re.findall(r"(\w+)=(\S+)", rest)))
        return self

    def on_hands(self, rest, see):
        hands = {seat: collections.Counter(parse(code)) for seat, code in see.items()}
        if self.over or self.hands is None:
            self.dealt = hands

    def on_deal(self, rest, see):
        if not self.over:  # the same deal again, after the tribute
            self.leads = see["leads"]
            return
        self.level, self.leads, self.over = int(see["level"]), see["leads"], False
        self.hands = {seat: collections.Counter(hand) for seat, hand in self.dealt.items()}
        everything = sum(self.hands.values(), collections.Counter())
        self.check(all(sum(hand.values()) == 27 for hand in self.hands.values()), "27 cards each")
        self.check(len(everything) == 54 and set(everything.values()) == {2}, "two whole decks")
        self.check(self.level == (self.levels["NS".count(self.last_order[0])] if self.last_order else 2), "the level")
        self.table, self.turn, self.passed, self.out, self.paid, self.returned = None, None, set(), "", {}, {}

    def pays(self):
        """Who gives a card to whom, by the last round's places. None when both Big Jokers are there."""
        first, second, third, last = self.last_order
        payers = [last] if partner(third) != last else [third, last]
        if sum(self.start[p][("joker", 101)] for p in payers) == 2:
            return None
        return payers

    def value(self, card):
        return 14.5 if card[1] == self.level else card[1]

    def tributes_done(self):
        """Before the first play: was the tribute right, and does the right player lead?"""
        if not self.last_order:
            self.check(not self.paid, "no tribute in the first round")
            return
        self.start = self.dealt
        payers = self.pays()
        if payers is None:
            self.check(not self.paid and self.leads == self.last_order[0], "both Big Jokers: no tribute, the first leads")
            return
        self.check(sorted(self.paid) == sorted(payers), f"{payers} pay")
        for payer, (card, to) in self.paid.items():
            best = max(self.value(c) for c in self.start[payer] if c != ("H", self.level))
            self.check(card != ("H", self.level) and self.value(card) == best, "the highest card, not a wild one")
        first, second = self.last_order[:2]
        if len(payers) == 1:
            self.check(self.paid[payers[0]][1] == first and self.leads == payers[0], "the last pays the first and leads")
        else:
            a, b = payers
            if self.value(self.paid[a][0]) == self.value(self.paid[b][0]):
                # the clock goes the other way round than the play
                top = ORDER[(ORDER.index(first) - 1) % 4]
            else:
                top = max(payers, key=lambda p: self.value(self.paid[p][0]))
            self.check(self.paid[top][1] == first and self.leads == top, f"{top} pays the first and leads")
            self.check(self.paid[partner(top)][1] == second, "the other card goes to the second")
        for payer, (_, to) in self.paid.items():
            self.check(self.returned.get(to, (0, 0))[1] == payer, "a card comes back")
            card = self.returned[to][0]
            self.check(card[1] <= 10 and card[1] != self.level, "a returned card is 10 or lower and no level card")

    def move(self, card, source, to):
        self.check(self.hands[source][card] > 0, "the card is in the hand")
        self.hands[source][card] -= 1
        self.hands[to][card] += 1

    def on_tribute(self, rest, see):
        payer, card = rest[0], parse(see["card"])[0]
        if payer not in self.paid:
            self.paid[payer] = (card, see["to"])
            self.move(card, payer, see["to"])

    def on_return(self, rest, see):
        source, card = rest[0], parse(see["card"])[0]
        if source not in self.returned:
            self.returned[source] = (card, see["to"])
            self.move(card, source, see["to"])

    def acts(self, seat):
        if self.turn is None:
            self.tributes_done()
            self.turn = self.leads
        self.check(seat == self.turn, f"it is {self.turn}'s turn")

    def on_play(self, rest, see):
        seat, kind = rest.split()[:2]
        self.acts(seat)
        cards, rank = parse(see["cards"]), int(see["rank"])
        self.check(not collections.Counter(cards) - self.hands[seat], "the cards are in the hand")
        self.check((kind, rank) in readings(cards, self.level), f"these cards are {readings(cards, self.level)}")
        if self.table:
            old, new = self.table, (kind, len(cards), strength(kind, rank, len(cards), self.level))
            same = old[0] == new[0] and old[1] == new[1]
            self.check(new[0] in BOMBS and (old[0] not in BOMBS or new[2] > old[2]) or same and new[2] > old[2],
                       f"it has to beat {old}")
        self.table, self.top, self.passed = (kind, len(cards), strength(kind, rank, len(cards), self.level)), seat, set()
        self.kinds[kind] += 1
        self.hands[seat] -= collections.Counter(cards)
        self.check(sum(self.hands[seat].values()) == int(see["left"]), "the number of cards left")
        if not self.hands[seat]:
            self.out += seat
        if len(self.out) < 3:
            self.turn = after(seat, self.out)

    def on_pass(self, rest, see):
        self.acts(rest[0])
        self.check(self.table, "who leads can't pass")
        self.passed.add(rest[0])
        if self.passed >= set(ORDER) - set(self.out) - {self.top}:
            lead = self.top
            if lead in self.out:
                lead = partner(lead) if partner(lead) not in self.out else after(lead, self.out)
            self.table, self.turn, self.passed = None, lead, set()
        else:
            self.turn = after(rest[0], self.out)

    def on_round_over(self, rest, see):
        self.check(len(self.out) == 3 and see["order"][:3] == self.out, "the places")
        self.last_order = see["order"]
        first = self.last_order[0]
        team = "NS".count(first)
        place = self.last_order.index(partner(first))
        before = list(self.levels)
        won = before[team] == 14 and place < 3
        self.levels[team] = 2 if won else min(14, before[team] + {1: 3, 2: 2, 3: 1}[place])
        for side in (0, 1):
            if before[side] == 14 and not won:
                self.misses[side] += 1
                if self.misses[side] == 3:
                    self.levels[side], self.misses[side] = 2, 0
        self.check(see["levels"] == f"{self.levels[0]},{self.levels[1]}", f"the levels are {self.levels}")
        self.over, self.won = True, won
        self.rounds += 1
        if won:
            self.last_order, self.misses = "", [0, 0]


def computer(job):
    """Four computer players of one level, whole rounds, from a seed. The referee reads along."""
    level, seed, rounds = job
    import random

    from guandan.ai import make_strategy, play_or_pass
    from guandan.ai.tribute import choose_ai_tribute_cards
    from guandan.engine.rounds import deal_next_round, set_dealt_round_starter
    from guandan.engine.rules.tributes import apply_tribute_flow
    from guandan.engine.state import make_initial_state
    from guandan.session_log import SEATS, cards_code, event_line

    random.seed(seed)
    rng, strategy, referee = random.Random(seed), make_strategy(level), Referee()
    state = make_initial_state(level=2, first_player=seed % 4, seed=seed)
    for number in range(rounds):
        hands = "hands " + " ".join(f"{SEATS[p]}={cards_code(hand)}" for p, hand in enumerate(state.hands))
        if referee.last_order:  # not the first round of a game
            order = list(previous.finish_order)
            pay, back = choose_ai_tribute_cards(tuple(order), state.hands, level=state.level, wild_card=state.wild_card,
                                                difficulties=[level] * 4)
            flow = apply_tribute_flow(order, state.hands, level=state.level, wild_card=state.wild_card,
                                      tribute_choices=pay, return_choices=back)
            state.history.extend(flow.events)
            set_dealt_round_starter(state, flow.first_player)
        while not state.finished:
            play_or_pass(state, state.turn_index, strategy, rng)
        referee.read([hands, *map(event_line, state.history)])
        if state.match_finished:
            state = make_initial_state(level=2, first_player=0, seed=seed + 1000 + number)
            referee = merge(Referee(), referee)
        else:
            previous = state
            state = deal_next_round(previous, seed=rng.randint(1, 10**6), first_player=0)
    return level, referee.rounds, referee.kinds


def merge(new, old):
    new.rounds, new.kinds = old.rounds, old.kinds
    return new


if __name__ == "__main__":
    import multiprocessing

    rounds = int(sys.argv[sys.argv.index("--rounds") + 1])
    levels = (3, 4) if "--deep" in sys.argv else (0, 1, 2)
    jobs = [(level, seed, rounds) for level in levels for seed in range(1, 4 if "--deep" in sys.argv else 3)]
    with multiprocessing.Pool() as pool:
        for level, done, kinds in pool.imap_unordered(computer, jobs):
            print(f"level {level + 1}: {done} rounds, {sum(kinds.values())} plays, all legal: {dict(kinds)}", flush=True)
