"""The program players start: options, then language and log, then the table."""
from __future__ import annotations

import argparse
import os
import sys

from . import lang, version_label


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="guandan",
        description="Guandan, the Chinese partnership card game with bombs, wild cards and tribute, against the computer.",
        epilog="New to it? Press 4 in the menu, or ? at the table. The game saves by itself when you leave.",
    )
    parser.add_argument("--lang", choices=lang.LANGUAGES, default="en", help="English, or the original Chinese (zh)")
    parser.add_argument("--version", action="version", version=f"Guandan {version_label()}")
    args = parser.parse_args(argv)
    lang.use(args.lang)  # before anything else is imported: see lang.py

    from .session_log import log, start_log

    start_log(version_label(), args.lang)
    from .storage.paths import adopt_upstream_saves
    from .tui.app import GuandanApp

    adopt_upstream_saves()
    # Textual draws on standard error on Linux and macOS; on standard output 2>file holds only the log
    sys.__stderr__ = sys.__stdout__
    code = GuandanApp().run() or 0
    log.info("end")
    # a computer player may still be thinking in its thread; everything is saved, so don't wait for it
    sys.stdout.flush()
    if sys.stderr is not None:
        sys.stderr.flush()
    os._exit(int(code))
