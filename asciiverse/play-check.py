"""Plays Guandan on any system: a whole round and its tribute against the computer, in
English; leaves in the middle of the next and goes on with it; looks at the replay; then
the original Chinese with the strongest computer players in the smallest window. A
referee checks every play in the log. Fails when something is not what it should be.
For the smoke workflow, and for a look before a release:

    python play-check.py PATH/TO/guandan
    (pip install pyte ptyprocess; on Windows pyte pywinpty)
"""
import os
import re
import shutil
import sys
import tempfile
import time

from referee import Referee
from table import Game

sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
program = os.path.abspath(sys.argv[1])
if program.endswith(".py"):
    program = [sys.executable, program]
CHINESE = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]")


def picture(game, show=True):
    time.sleep(0.3)
    text = "\n".join(line.rstrip() for line in game.lines())
    if show:
        print(text)
    return text


def english(game, show=False):
    text = picture(game, show)
    assert not CHINESE.search(text), text
    return text


print("--- a round, in English at 100x30")
home = tempfile.mkdtemp(prefix="guandan-check-")
game = Game(program, home)
game.wait("the menu", lambda: game.shows("How to play") and game.shows("Quit"))
english(game, show=True)
game.asks("4", "The idea")
english(game)
game.asks("\x1b", "New game")
game.asks("1", "Grandmaster")
english(game)
game.key("1")
game.wait("the table", lambda: game.state().get("phase") == "play")
sizes = [(80, 24), (140, 48), (100, 30)]
if game.my_turn():
    time.sleep(0.6)
    hand = [line for line in game.lines() if "♠" in line]
    game.table_key("s")
    time.sleep(0.6)
    assert [line for line in game.lines() if "♠" in line] != hand, "S sorts"
    game.table_key("S")
    time.sleep(0.6)
    assert [line for line in game.lines() if "♠" in line] == hand, "Shift+S goes back"
turns = 0
while game.my_turn():
    game.plays()
    turns += 1
    if turns in (2, 3, 4):
        cols, rows = sizes[turns - 2]
        game.resize(cols, rows)
        game.wait(f"the table at {cols}x{rows}", lambda: game.state()["size"] == f"{cols}x{rows}")
        game.my_turn()
        game.wait("the hand", lambda: game.shows("Your hand") and game.shows("Leave") and game.shows("esc Back"))
        english(game, show=cols == 80)
game.wait("the result", lambda: game.shows("Round over"))
result = english(game, show=True)
assert "1st" in result and "goes up to" in result and "Next round, level" in result
game.wait("the record", lambda: os.path.isdir(os.path.join(home, "state", "guandan", "history"))
          and os.listdir(os.path.join(home, "state", "guandan", "history")))
print("         a card for the tribute:", game.next_round())
for _ in range(3):
    if game.my_turn():
        game.plays()
assert game.my_turn(), "the second round is over already"
english(game, show=True)
referee = Referee().read(game.log_lines())
assert referee.rounds == 1 and sum(referee.kinds.values()) > 25, referee.kinds
print(f"         {turns} turns of ours; the referee has seen {sum(referee.kinds.values())} plays: {dict(referee.kinds)}")
left = game.state()["left"]
hand = game.logged("hands")
game.asks("\x1b", "New game")
game.asks("2", "Cards left")
sizes_left = [left.split(",")[i] for i in (0, 1, 2, 3)]
assert "East {} / South {} / West {} / North {}".format(*sizes_left) in english(game, show=True)
game.key("\x11")
assert game.leaves() == 0
assert game.logged("start") and game.logged("end") == [""], "the log has no start or end"

print("--- the same game goes on, and the replay")
game = Game(program, home)
game.wait("the menu", lambda: game.shows("How to play"))
game.asks("2", "Cards left")
game.key("enter")
game.wait("the table", lambda: game.state().get("phase") == "play")
assert game.state()["left"] == left and game.state()["round"] == "2", (game.state(), left)
if game.my_turn():
    game.plays()
game.my_turn()
game.asks("\x1b", "New game")
game.asks("3", "rounds shown: 1")
game.asks("r", "Replay")
game.wait("the replay", lambda: game.shows("Cards are dealt") or game.shows("Round over"))
game.asks("\x1b[H", "step 1 of")
game.asks("right", "step 2 of")
english(game, show=True)
game.key("\x11")
assert game.leaves() == 0
wrote = sorted(name for name in os.listdir(home) if name not in ("temp", "guandan.log"))
print("         wrote:", wrote, os.listdir(os.path.join(home, "state")), "temporary files:", os.listdir(game.temp))
assert wrote == ["state"] and os.listdir(os.path.join(home, "state")) == ["guandan"], wrote
assert not os.listdir(game.temp)

print("--- the original Chinese with the strongest players at 80x24, and an old installation's records")
old = tempfile.mkdtemp(prefix="guandan-check-")
shutil.copytree(os.path.join(home, "state", "guandan"), os.path.join(old, ".guandan"))
os.remove(os.path.join(old, ".guandan", "savegame.json"))
game = Game(program, old, 80, 24, args=["--lang", "zh"])
game.wait("the menu", lambda: any("掼" in line for line in game.lines()))
picture(game)
game.key("1")
time.sleep(1)
game.key("5")
game.wait("the table", lambda: game.state().get("phase") == "play")
for _ in range(2):
    assert game.my_turn(90)
    game.plays()
assert game.my_turn(90)
picture(game)
referee = Referee().read(game.log_lines())
print("         plays:", dict(referee.kinds))
assert sum(referee.kinds.values()) >= 2
game.key("\x11")
assert game.leaves() == 0
assert os.listdir(os.path.join(old, "state", "guandan", "history")), "the old records were not copied"
print("ok")
