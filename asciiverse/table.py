"""Guandan in a pseudo-terminal on any system, and a player who takes the game's own
hints, for play-check.py and record-preview.py. Needs pyte and ptyprocess (on Windows
pywinpty).

Every start has a home and a temporary folder of its own, never the real one. The player
reads the state lines the game writes to its log at LOG_LEVEL=debug.
"""
import ctypes
import os
import re
import sys
import threading
import time

import pyte

WINDOWS = sys.platform == "win32"
KEYS = {"enter": "\r", "esc": "\x1b", "up": "\x1b[A", "down": "\x1b[B", "right": "\x1b[C", "left": "\x1b[D",
        "backspace": "\x7f", "quit": "\x11"}
# what pyte would print or misread: window titles, and private sequences other than ?
STRAY = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[<>=][0-9;:]*[a-zA-Z]|\x1b\[\?[0-9;]*\$p")
WHOLE = re.compile(r"\x1b\[[0-9;:<>=?$]*[a-zA-Z]|\x1b\][^\x07]*\x07|\x1b[^\[\]]")


class Game:
    def __init__(self, program, home, cols=100, rows=30, args=(), log="debug", env=()):
        self.log = os.path.join(home, "guandan.log")
        open(self.log, "w").close()
        self.temp = os.path.join(home, "temp")
        os.makedirs(self.temp, exist_ok=True)
        self.pause = 0.0  # after every key; the preview is typed by a human being
        self.screen = pyte.Screen(cols, rows)
        self.stream = pyte.Stream(self.screen)
        self.lock = threading.Lock()
        self.asking = threading.Lock()
        self.output = []  # (seconds since the start, text)
        environment = {k: v for k, v in os.environ.items()
                       if not k.startswith(("VTE_", "TERM_PROGRAM", "KITTY_", "WT_", "TMUX", "TEXTUAL"))}
        environment.update(
            HOME=home, USERPROFILE=home, XDG_STATE_HOME=os.path.join(home, "state"),
            TMPDIR=self.temp, TEMP=self.temp, TMP=self.temp, LOG_LEVEL=log,
            TERM="xterm-256color", COLORTERM="truecolor", LANG="C.UTF-8", USER="player", LOGNAME="player")
        environment.update(env)
        command = [*([program] if isinstance(program, str) else program), *args]
        self.started = time.time()
        if WINDOWS:
            from winpty import PtyProcess
            ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)
            self.pty = PtyProcess.spawn(["cmd.exe", "/c", *command, "2>" + self.log], dimensions=(rows, cols), env=environment)
        else:
            from ptyprocess import PtyProcessUnicode
            self.pty = PtyProcessUnicode.spawn(
                ["/bin/sh", "-c", 'log=$1; shift; exec "$@" 2>"$log"', "sh", self.log, *command],
                dimensions=(rows, cols), env=environment)
        threading.Thread(target=self.read, daemon=True).start()
        threading.Thread(target=self.draw, daemon=True).start()

    def read(self):
        while True:
            try:
                text = self.pty.read(65536)
            except Exception:
                return
            for query, answer in (("\x1b[6n", "\x1b[1;1R"), ("\x1b[c", "\x1b[?62;22c")):
                if query in text:
                    self.pty.write(answer)
            self.output.append((time.time() - self.started, text))

    def draw(self):
        done, rest = 0, ""
        while True:
            new = len(self.output)
            if new == done:
                if not self.alive():
                    return
                time.sleep(0.005)
                continue
            text = rest + "".join(text for _, text in self.output[done:new])
            done = new
            cut = text.rfind("\x1b")
            rest = text[cut:] if cut >= 0 and len(text) - cut < 60 and not WHOLE.match(text[cut:]) else ""
            text = text[:len(text) - len(rest)] if rest else text
            with self.lock:
                self.stream.feed(STRAY.sub("", text))

    def alive(self):
        with self.asking:  # two threads ask, and ptyprocess can't take that
            return self.pty.isalive()

    def lines(self):
        with self.lock:
            return list(self.screen.display)

    def shows(self, text):
        return any(text in line for line in self.lines())

    def logged(self, what):
        """The log's lines that start with these words, without them."""
        with open(self.log, encoding="utf-8", errors="replace") as file:
            return re.findall(rf"^\d+ [A-Z]+ {what}\b(.*)$", file.read(), re.M)

    def wait(self, what, ready, seconds=30, say=True):
        end = time.time() + seconds
        while not ready():
            if time.time() > end or not self.alive():
                print("\n".join(self.lines()))
                with open(self.log, encoding="utf-8", errors="replace") as file:
                    print(file.read()[-3000:])
                self.stop()
                sys.exit(f"MISSING: {what}")
            time.sleep(0.01)
        if say:
            print(f"{time.time() - self.started:5.1f} s  {what}", flush=True)

    def key(self, name):
        self.pty.write(KEYS.get(name, name))
        time.sleep(self.pause)

    def asks(self, name, words):
        """A key that opens a page: until these words are on it."""
        self.key(name)
        self.wait(f"{words!r} after {name!r}", lambda: self.shows(words))

    def resize(self, cols, rows):
        with self.lock:
            self.screen.resize(rows, cols)
            self.screen.reset()
        self.pty.setwinsize(rows, cols)

    def leaves(self, seconds=15):
        end = time.time() + seconds
        while self.alive() and time.time() < end:
            time.sleep(0.05)
        if self.alive():
            self.stop()
            sys.exit("MISSING: it ends")
        print(f"{time.time() - self.started:5.1f} s  ended, code {self.pty.exitstatus}", flush=True)
        return self.pty.exitstatus

    def quit(self):
        self.pty.write(KEYS["quit"])
        return self.leaves()

    def stop(self):
        if self.alive():
            self.pty.terminate(force=True)

    # the player at the table

    def state(self):
        """The newest state line of the log: turn, phase, cards left, what is selected."""
        lines = self.logged("state")
        return dict(re.findall(r"(\w+)=(\S+)", lines[-1])) if lines else {}

    def table_key(self, name):
        """A key the table answers with a new state line."""
        before = len(self.logged("state"))
        self.key(name)
        self.wait(f"the table takes {name!r}", lambda: len(self.logged("state")) > before, say=False)

    def my_turn(self, seconds=60):
        """Waits for the other players. False when the round is over."""
        self.wait("our turn", lambda: (see := self.state()) and see["busy"] == "0" and (
            see["phase"] == "over" or see["phase"] == "play" and see["turn"] == "E"), seconds, say=False)
        return self.state()["phase"] == "play"

    def plays(self):
        """Takes the game's first hint, or passes. Returns the log's line for it."""
        done = len(self.logged("play E")) + len(self.logged("pass E"))
        hints = len(self.logged("hint"))
        self.key("t")
        self.wait("a hint", lambda: len(self.logged("hint")) > hints, say=False)
        time.sleep(2 * self.pause)
        self.key("p" if self.logged("hint")[-1].strip() == "-" else "enter")
        self.wait("our play", lambda: len(self.logged("play E")) + len(self.logged("pass E")) == done + 1, say=False)

    def next_round(self):
        """N, and a card for the tribute if we have to choose one."""
        rounds = len(self.logged("round-over"))
        self.table_key("n")
        self.wait("the tribute", lambda: self.shows("Choose a") or self.state()["phase"] == "play", say=False)
        time.sleep(0.3 + 4 * self.pause)
        chosen = self.shows("Choose a")
        if chosen:
            self.key("enter")
        self.wait("the next round", lambda: self.state()["phase"] == "play", say=False)
        assert len(self.logged("round-over")) == rounds
        return chosen

    def log_lines(self):
        """The whole log without times and levels, for the referee."""
        with open(self.log, encoding="utf-8", errors="replace") as file:
            return re.findall(r"^\d+ [A-Z]+ (.*)$", file.read(), re.M)
