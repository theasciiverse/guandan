# Changes from upstream

This is the Asciiverse packaging of [Guandan](https://github.com/itsVicOC/guandan) by vic
(itsVicOC), the Chinese card game against the computer, in Python with Textual (MIT,
`LICENSE`). Upstream is the `upstream` remote; this build is `main` at f74b8d4 (October 9,
2026), its tag v0.8.7-beta.1. The `asciiverse` branch carries the changes below. The rules
and the computer players are upstream's.

## English

**The English is ours, not the author's**, and no Chinese speaker has read it yet.
Upstream is in Chinese only.

- `src/guandan/lang.py` (new) holds every English text beside its Chinese, which stays
  where upstream has it, wrapped in `tr`, so merges stay easy. The packaged game starts in
  English, `--lang zh` plays the original. Upstream's desktop edition stays Chinese.
- The page with the rules is written anew for people who never played Guandan, by what
  this game does, with the terms of English descriptions (full house, tube, plate,
  tribute). It isn't a translation of upstream's page.
- The fifth level is named after a real player in Chinese; in English it is "Grandmaster".
- Cards in English always show their suit as a symbol: `10♥`, `★2♥`, `joker`, `JOKER`.
- `asciiverse/test_english.py` (new) fails on a missing translation, a Chinese character
  on an English screen, or a text that is cut off.

## The table

- **Smaller terminals** (`tui/layout.py`, `tui/app.py`, `tui/screens/`): upstream is made
  for 140x48. Below 118x46 the four players are lines inside the table, the hand takes as
  many rows as it needs, and pages get closer together, down to 80x24. The game no longer
  asks the terminal to change its size.
- **Hand**: up and down move between the rows of cards; cards can be clicked.
- **Level cards** stand between the jokers and the aces in the hand, because that is what
  they beat; upstream sorts them by their number. In a straight, tube or plate they keep
  their number's place (`engine/hand.py`, `ui/hand_organizer.py`).
- **Shift+S**, back to the plain order, works in terminals that send it as a plain S.
- **End of a round**: the places, the levels and the misses at A are on the table. The
  level A is written A instead of 14.
- **Tribute**: the cards to choose from are in order, Enter takes the marked one, and the
  hand stays in sight.
- Esc at the table goes to the menu, not to the choice of levels. Enter on the page of the
  saved game goes on with it. The replay follows its steps, and Home, End and the arrows
  work there. Textual's command palette is off.

## Code

- **Wild cards** (`ui/session.py`): cards that can be read in two ways, such as 7788 with
  two wild cards (a plate or a tube), were read as the stronger one only and then refused
  when the other would have beaten the table. The game now takes the reading that does.
- **Saves** (`storage/paths.py`): in `$XDG_STATE_HOME/guandan`, on Windows
  `%LOCALAPPDATA%\guandan`. What upstream's edition kept in `~/.guandan` is copied once.
  `GUANDAN_DATA_DIR` still works.
- **Options** (`terminal.py`, new): `--lang`, `--version`, `--help`.
- **Session log** (`session_log.py`, new): `LOG_LEVEL=info guandan 2>guandan.log` has
  every deal, tribute, play, pass and result; `debug` adds the hands and the state of the
  table. The picture goes to standard output on every system for that; Textual uses
  standard error on Linux and macOS.
- `tests/test_tui.py`: three tests set the size of the terminal, since they look at the
  layout for big ones.

The game makes no sound, opens no connections and looks for no updates.

## Packaging

- `asciiverse/build.sh`, `asciiverse/build-linux.sh`, `asciiverse/start.py`,
  `asciiverse/requirements.txt` (new): compile the terminal game with Nuitka into a folder
  that needs no Python, at the package versions of upstream's `uv.lock`. The computer
  players' tables (`ai/profiles/*.json`) lie beside the program there: a folder
  `guandan` can't be next to a program `guandan` (`ai/profiles/__init__.py`).
  `asciiverse/measure.py` (new) measures its size and start.
- `asciiverse/referee.py` (new): checks every deal, tribute, play and result in the
  game's log against the rules, without using the game's own code for them.
- `.github/workflows/asciiverse-release.yml` (new): av archives for Linux, macOS and
  Windows, on x86-64 and ARM64, plus SHA256SUMS, on a `*-av.*` tag.
- `.github/workflows/asciiverse-smoke.yml`, `asciiverse/smoke-local.py`,
  `asciiverse/play-check.py`, `asciiverse/table.py` (new): hub's smoke test against this
  repo's own release, then a round and its tribute by script.
- Upstream's workflows (`ai-arena.yml`, `ci.yml`, `desktop-release.yml`) are removed.
- `asciiverse/record-preview.py` (new): the catalog preview.
- `asciiverse/guandan.toml`, `.md`, `.cast` (new): the catalog manifest, store page and
  preview.
- `README.md` is ours, upstream's is `README.zh.md`; `CLAUDE.md`, `PATCHES.md` and
  `UPSTREAM.md` are new.
