#!/usr/bin/env python3
"""Records the catalog preview, asciiverse/guandan.cast (hub/RECORDING.md): the first
tricks of a round at 100x30, played by asciiverse/table.py at a human pace.

    python3 asciiverse/record-preview.py out/guandan [out.cast]

Plays until a take is right. Needs pyte and ptyprocess.
"""
import json
import os
import sys
import tempfile
import time

from table import Game

program = os.path.abspath(sys.argv[1])
if program.endswith(".py"):
    program = [sys.executable, program]
here = os.path.dirname(os.path.abspath(__file__))
target = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "guandan.cast")


def show(game):
    """One take, or None: the hand in groups, five tricks or so, and a bomb."""
    game.key("s")
    time.sleep(1.2)
    marks = []
    while time.time() - game.started < 46 and game.my_turn():
        time.sleep(1.2)
        game.plays()
        marks.append((round(time.time() - game.started, 1), game.logged("play")[-1].split()[1]))
        kinds = {line.split()[1] for line in game.logged("play")}
        if time.time() - game.started > 28 and len(kinds) >= 4 and kinds & {"bomb", "straight_flush"}:
            game.my_turn()
            time.sleep(2)
            return marks
    return None


for take in range(1, 30):
    game = Game(program, tempfile.mkdtemp())
    game.pause = 0.45
    game.wait("the menu", lambda: game.shows("How to play"))
    time.sleep(1.2)
    game.asks("1", "Grandmaster")
    time.sleep(0.8)
    game.key("2")
    game.wait("the table", lambda: game.state().get("phase") == "play")
    marks = show(game)
    end = time.time() - game.started
    game.stop()
    print(f"take {take}: {end:.0f} s, {marks}", flush=True)
    if marks and 25 < end < 58:
        break
else:
    sys.exit("none of the takes was right")

header = {"version": 3, "term": {"cols": 100, "rows": 30, "type": "xterm-256color"},
          "timestamp": int(time.time()), "idle_time_limit": 2.0,
          "command": "guandan", "title": "Guandan",
          "env": {"TERM": "xterm-256color", "COLORTERM": "truecolor", "LANG": "C.UTF-8"}}
with open(target, "w", encoding="utf-8") as file:
    file.write(json.dumps(header) + "\n")
    before = 0.0
    for at, text in list(game.output):
        if at <= end:
            file.write(json.dumps([round(at - before, 3), "o", text], ensure_ascii=False) + "\n")
            before = at
print(f"{target}: {end:.0f} s, {os.path.getsize(target) / 1e6:.2f} MB")
