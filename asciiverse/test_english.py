"""The English edition: every text has a translation, and no Chinese character or
cut-off text is on any English screen. Plays rounds with tribute in an 80x24
window, in memory: no terminal, no sound, saves in a temporary folder.

    PYTHONPATH=src python asciiverse/test_english.py            (half a minute)
    PYTHONPATH=src python asciiverse/test_english.py --show     (and prints the screens)
"""
import ast
import asyncio
import os
import pathlib
import random
import re
import string
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
os.environ["GUANDAN_DATA_DIR"] = tempfile.mkdtemp(prefix="guandan-test-")
SHOW = "--show" in sys.argv
CHINESE = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]")

from guandan import lang  # noqa: E402

lang.use("en")

# not in the packaged game, or not for the screen
NOT_SHOWN = ("/gui/", "cli.py", "lang.py", "/ai/benchmark.py", "maintenance.py")
NOT_TEXT = {"玩家"}  # the default name in the profile, which no screen shows


def texts():
    """Every Chinese literal outside comments has to be in tr(), and tr() has to know it."""
    wrong, count = [], 0
    for path in sorted((HERE / "src/guandan").rglob("*.py")):
        if any(part in path.as_posix() for part in NOT_SHOWN):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        fine = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "").endswith("_TEXT") for t in node.targets):
                fine.add(id(node.value))  # the Chinese rules pages; English has its own
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr":
                assert all(isinstance(arg, ast.Constant) for arg in node.args), (path, node.lineno)
                fine.update(map(id, node.args))
                key, *place = (arg.value for arg in node.args)
                english = lang.ENGLISH.get(f"{place[0]}|{key}" if place else key)
                count += 1
                if english is None:
                    wrong.append(f"{path.name}:{node.lineno}: no English for {key!r}")
                    continue
                fields = [{f for _, f, _, _ in string.Formatter().parse(text) if f} for text in (key, english)]
                if fields[1] - fields[0]:
                    wrong.append(f"{path.name}:{node.lineno}: {fields[1] - fields[0]} not in {key!r}")
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in fine \
                    and CHINESE.search(node.value) and node.value not in NOT_TEXT:
                wrong.append(f"{path.name}:{node.lineno}: not in tr(): {node.value!r}")
    for key, english in lang.ENGLISH.items():
        if CHINESE.search(english) or re.search("[\u2013\u2014]", english):
            wrong.append(f"a Chinese character or a dash in the English of {key!r}")
    assert not CHINESE.search(lang.RULES + lang.CONTROLS)
    assert not wrong, "\n".join(wrong)
    print(f"texts: {count} uses, {len(lang.ENGLISH)} in the table")


def look(app, title):
    """The screen as text; fails on Chinese, and on text cut off at the end of a line."""
    lines = [strip.text for strip in app.screen._compositor.render_strips()]
    if SHOW:
        print(f"== {title} {app.size.width}x{app.size.height}")
        print("\n".join(line.rstrip() for line in lines))
    text = "\n".join(lines)
    assert not CHINESE.search(text), (title, [line for line in lines if CHINESE.search(line)])
    assert "…" not in text, (title, [line for line in lines if "…" in line])
    seen.add(title)
    return text


seen = set()


async def play(cols, rows, seed, rounds):
    from guandan.tui.app import GuandanApp
    from guandan.tui.screens.confirm import TributeChoiceModal
    from guandan.tui.screens.game import GameScreen
    from guandan.tui.screens.replay import ReplayScreen

    # no waiting between the computer players
    wait = GameScreen.set_timer
    GameScreen.set_timer = lambda self, delay, callback=None, **more: wait(self, 0.001, callback, **more)
    random.seed(seed)
    app = GuandanApp()
    async with app.run_test(size=(cols, rows)) as pilot:
        async def until(what, ready):
            for _ in range(3000):
                if ready():
                    return
                await pilot.pause(0.005)
            print("\n".join(strip.text for strip in app.screen._compositor.render_strips()))
            raise AssertionError(what)

        async def screen(key, words, title):
            await pilot.press(key)
            await until(title, lambda: words in "\n".join(s.text for s in app.screen._compositor.render_strips()))
            return look(app, title)

        await pilot.pause()
        assert "Quit" in look(app, "menu")
        rules = await screen("4", "The idea", "rules")
        for _ in range(12):
            await pilot.press("pagedown")
            await pilot.pause(0.05)
            rules = look(app, "rules")
        assert "Ctrl+Q" in rules, rules
        await screen("escape", "1  New game", "menu")
        await screen("3", "Past rounds", "history")
        await pilot.press("escape")
        await screen("2", "Continue", "continue")
        await pilot.press("escape")
        await screen("1", "Grandmaster", "level")
        await pilot.press("1")
        await until("the table", lambda: isinstance(app.screen, GameScreen))
        game = app.screen
        session = game.session
        for number in range(1, rounds + 1):
            await until("the round", lambda: session.round_index == number)
            while not session.state.finished:
                await until("my turn", lambda: not game._ai_running and (
                    session.state.finished or session.state.turn_index == 0))
                # the line of keys is drawn a little later
                await until("the keys", lambda: "Back" in app.screen._compositor.render_strips()[-1].text)
                text = look(app, "table")
                assert "Your hand" in text or "You're out" in text or "is empty" in text, text
                assert "Leave" in text and "Back" in text.splitlines()[-1], text
                if session.state.finished:
                    break
                hand = [f"{c.rank}{c.suit}" for c in game._hand_cards]
                assert len(game._card_places) == len(hand), (len(game._card_places), len(hand))
                drawn = app.screen.query_one("#my-hand").region
                assert drawn.bottom <= app.screen.query_one("#round-actions").region.y, "the hand is cut off"
                events = len(session.state.history)
                if not session.state.table and random.random() < 0.2:
                    await pilot.press("p")
                    assert "You can't do that" in look(app, "no pass")
                if random.random() < 0.2:
                    await pilot.press(random.choice("sSgk"), "down", "up")
                    look(app, "sorted")
                await pilot.press("t")
                text = look(app, "hint")
                await pilot.press("enter" if game._hand_selected_indices else "p")
                await pilot.pause()
                assert len(session.state.history) > events, (game._last_action, look(app, "stuck"))
            # on a slow machine the end of the round is drawn a little later
            await until("the end of the round", lambda: any(
                words in strip.text for strip in app.screen._compositor.render_strips()
                for words in ("Next round, level", "wins the game")))
            text = look(app, "round over")
            if session.state.match_finished:
                assert "wins the game" in text, text
                break
            assert "Next round, level" in text, text
            await pilot.press("n")
            await until("the next round", lambda: isinstance(app.screen, TributeChoiceModal) or not session.is_next_game_pending())
            if isinstance(app.screen, TributeChoiceModal):
                await pilot.pause()
                assert "Choose a" in look(app, "tribute")
                await pilot.press("enter")
                await until("the choice", lambda: app.screen is game)
            await until("the cards", lambda: not session.is_next_game_pending())
        await until("my turn", lambda: not game._ai_running)
        await pilot.press("escape")
        await until("the menu", lambda: app.screen is not game)
        await screen("2", "Computer players", "saved game")
        assert "Continue" in look(app, "saved game")
        await pilot.press("escape")
        await screen("1", "Give it up", "a game in progress")
        await pilot.press("escape")
        await screen("3", "Games:", "records")
        await pilot.press("r")
        await until("the replay", lambda: isinstance(app.screen, ReplayScreen))
        for key in ("home", "right", "right", "right", "end", "left"):
            await pilot.press(key)
            await pilot.pause()
            assert " Last " in look(app, "replay")
            if key == "home":
                assert app.screen._event_index == 0
        assert app.screen._event_index == len(app.screen._events) - 2
        await pilot.press("escape", "escape")
    print(f"{cols}x{rows}: {rounds} rounds, {', '.join(sorted(seen))}")


if __name__ == "__main__":
    if "--play" in sys.argv:
        cols, rows, seed, rounds = map(int, sys.argv[sys.argv.index("--play") + 1:][:4])
        asyncio.run(play(cols, rows, seed, rounds))
        assert {"tribute", "no pass", "sorted", "replay", "records", "saved game"} <= seen, seen
        sys.exit()
    texts()
    # at the same time, each in a process of its own
    runs = [subprocess.Popen([sys.executable, *sys.argv, "--play", *run.split()])
            for run in ("80 24 3 3", "100 30 5 2", "140 48 4 2")]
    codes = [run.wait() for run in runs]
    assert not any(codes), codes
    print("ok")
