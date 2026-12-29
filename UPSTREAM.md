# For upstream

What could go back to [itsVicOC/guandan](https://github.com/itsVicOC/guandan).
Nothing has been sent; David decides.

1. The English (`src/guandan/lang.py`), if wanted.
2. A legal play with two wild cards is refused when its stronger reading doesn't fit the
   table: 7788 with two wild cards on a tube (`play_human_cards` in `ui/session.py`).
3. The layout for terminals below 118x46 (`tui/`).
4. Home, End and the arrows don't reach the replay: its scroll area takes them.
5. After a round the team at A reads as level 14.
6. Shift+S does nothing in most terminals, which send it as `S` (`BINDINGS` in
   `tui/screens/game.py`).
7. The plain order of the hand puts level cards at their number, not above the ace.
