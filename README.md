# Guandan

*Two decks, four players, bombs with up to ten cards.* Guandan ("throwing eggs", say
gwan-dan) is one of China's favorite card games: get rid of your 27 cards, help your
partner get rid of theirs, and take your team from level 2 all the way to the ace.

This is the Asciiverse edition of the terminal game in vic's
https://github.com/itsVicOC/guandan . **The English is ours, not the author's**, and
`PATCHES.md` lists what else this edition changes. The original Chinese is still in it:
start it with `--lang zh`. The author's own README is [README.zh.md](README.zh.md).

## Play

    av install guandan
    av play guandan

It runs on Linux, macOS and Windows and needs a UTF-8 terminal of **80x24 or larger**.
From 118x46 on, the four players sit around the table. The game is written in Python, but
you need none: an archive from this repository's releases has everything in it. Keep its
files together and start `guandan`.

New to Guandan? *How to play* in the menu, or `?` at the table, has all the rules.

## Controls

| Key | |
|---|---|
| Arrows | move over your cards |
| Space | select a card, or let go of it |
| Enter | play what you selected |
| P | pass |
| T | hint; again for the next one |
| S | sort: best groups, by rank, by suit, by count (Shift+S: back to the plain order) |
| G | select the whole group under the cursor |
| K | lock what you selected as a group, or unlock it |
| N | next round |
| ? | rules and keys |
| Esc | leave; the game is saved |
| Ctrl+Q | quit |

Cards and buttons can be clicked, too. The computer plays the other three at one of five
levels; the last two think for some seconds.

## Options

- `--lang en` or `--lang zh`: the language

The saved game, the records and the settings are in `$XDG_STATE_HOME/guandan`
(`~/.local/state/guandan`), on Windows in `%LOCALAPPDATA%\guandan`. The first start copies
what the author's edition kept in `~/.guandan`.

If something goes wrong, `LOG_LEVEL=debug guandan 2>guandan.log` keeps a log.

## Network

The game opens no connections.

## Run or build from source

With Python 3.10 or newer:

    git clone https://github.com/theasciiverse/guandan.git
    cd guandan
    python3 -m pip install -r asciiverse/requirements.txt
    python3 asciiverse/start.py

`asciiverse/test_english.py` tests the English, `pytest tests` is the author's test suite.
`asciiverse/build-linux.sh` (with docker) and `asciiverse/build.sh` (macOS, Windows) make
the packaged game in `out/`. The author's desktop edition (`src/guandan/gui`) is in this
repository, unchanged and in Chinese, but not in the packaged game.

## License

MIT, see [LICENSE](LICENSE). The packaged game contains Python and the packages Textual,
Rich, Pygments, markdown-it-py, mdit-py-plugins, linkify-it-py, uc-micro-py, mdurl,
platformdirs, typing_extensions and filelock; their licenses are in `LICENSE-python.txt`
and `LICENSES-packages.txt`.
