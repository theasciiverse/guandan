# Guandan (Asciiverse packaging)

vic's Guandan (Python 3.10+, Textual, MIT), packaged for the Asciiverse catalog (id and
binary `guandan`, kind `game`, genre `card`). Not our code: keep our changes small and
separate, and list every one in PATCHES.md. The rules and the computer players stay as
upstream made them.

- `upstream` is github.com/itsVicOC/guandan (branch `main`; never push its tags); ours is
  branch `asciiverse`, `origin` github.com/theasciiverse/guandan.
- Only the terminal edition is packaged; `src/guandan/gui` stays Chinese and as it is.
- Run: `python3 asciiverse/start.py`, needs `asciiverse/requirements.txt`. Test:
  `asciiverse/test_english.py` (half a minute) and upstream's `pytest tests`.
- The English is ours: `src/guandan/lang.py`, keyed by upstream's Chinese. After a merge
  wrap new texts in `tr` and run `test_english.py`: it names what is missing and what
  doesn't fit. Its `RULES` page is our own: compare it when upstream's rules change.
- `asciiverse/referee.py` knows the rules on its own, checks the computer players and
  reads the game's log. Keep it free of the game's rule code.
- Build: `asciiverse/build-linux.sh` (docker), `asciiverse/build.sh` elsewhere; both
  leave the archive's contents in `out/`. `asciiverse/measure.py` measures it.
- Play it by script: `python3 asciiverse/play-check.py out/guandan` (a minute).
  `asciiverse/table.py` plays the game's hints by the log's state lines.
- Release: tag `v<version>-av.<n>`, push it, then run `asciiverse-smoke.yml` with that tag.
- Preview: `python3 asciiverse/record-preview.py out/guandan`.
- Catalog drafts: `asciiverse/guandan.toml` and `.md`, copied to hub.
