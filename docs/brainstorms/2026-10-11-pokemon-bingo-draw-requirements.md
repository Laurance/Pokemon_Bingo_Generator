---
date: 2026-10-11
topic: pokemon-bingo-draw
---

# Pokémon Bingo Draw — Requirements

## Summary

A local web page that draws Pokémon one at a time for a bingo game played with the printed
cards in `pokemon-bingo-cards.pdf`. A big Generate button runs a short image-shuffle animation
and lands on a random not-yet-drawn Pokémon; drawn Pokémon accumulate in a history panel; every
game is archived to its own CSV, and the game survives page refreshes and app restarts.

---

## Key Decisions

- **Flask over Django or FastAPI.** Single user, single page, no database, no auth. Flask gives
  server-rendered templates and static files with minimal setup; Django's ORM/admin/migrations
  and FastAPI's API-first shape add carrying cost without benefit. A server is still needed
  (rather than a static page) because the app must write history CSVs to disk and resume games.
- **Draw without replacement, uniformly random.** Each Generate picks uniformly among the
  Pokémon not yet drawn in the current game. The pick is decided by the app, not by where the
  animation happens to stop.
- **Animation cycles all 24, not just the remaining ones.** Chosen for a fuller-looking
  shuffle; already-drawn Pokémon may flash by late in the game. The final image is always the
  actual pick.
- **History is written per draw.** Each draw is appended to the game's CSV immediately, so
  partial games, early resets, and crashes never lose a recorded draw.
- **Reset clears the screen, not the archive.** The current game's CSV is kept on disk;
  the confirmation wording reflects this ("clear the current game"), not "lose all history".
- **Official artwork from PokeAPI.** Images are downloaded once into the images folder; any
  file can be swapped by hand later.

---

## Requirements

**Pokémon catalogue**

- R1. The Pokémon list lives in `pokemon.csv`: one Pokémon per line, first column the name,
  second column the path to its image.
- R2. An images folder holds one image per Pokémon (24 total, matching the printed cards),
  initially populated with official artwork.
- R3. The app reads the catalogue from the CSV, so adding, removing, or re-imaging a Pokémon
  requires only editing the CSV and images folder.

**Drawing**

- R4. A large, prominent Generate button draws one Pokémon.
- R5. Each draw is uniformly random among Pokémon not yet drawn in the current game; a drawn
  Pokémon never reappears until the game is reset.
- R6. On Generate, an animation flashes Pokémon images (from all 24, in random order) every
  0.1 s for about 3 seconds, then settles on the drawn Pokémon, showing its image and name.
- R7. Generate cannot be triggered again while an animation is running.
- R8. When every Pokémon has been drawn, Generate becomes disabled; only Reset remains usable.

**History panel**

- R9. A history panel on the right side of the screen lists every Pokémon drawn in the current
  game, each with name and image.
- R10. The panel scrolls independently when it outgrows the screen.
- R11. The newest draw is added to the panel once its animation finishes (not before, so the
  panel doesn't spoil the result).

**Reset**

- R12. A small Reset game button opens a confirmation popup with Yes and No buttons, warning
  that the current game will be cleared.
- R13. Yes ends the current game, clears the drawn set and the history panel, re-enables
  Generate, and starts a new game. No closes the popup with nothing changed.

**Persistence and archive**

- R14. Each game writes its own CSV file named with a sequential run number and the game's
  start date-time, so files sort chronologically.
- R15. Each row records the draw order number, the Pokémon name, and the time it was drawn.
- R16. Rows are appended as each draw happens; the file of a reset or unfinished game is kept.
- R17. After a page refresh or app restart, the current game resumes exactly: same drawn
  Pokémon, same history panel, Generate disabled if the game was complete.

**Look and feel**

- R18. Bootstrap-based layout: main draw area with the Generate button on the left/centre,
  history panel on the right.

---

## Acceptance Examples

- AE1. **Covers R5, R8.** Given 23 Pokémon drawn, when Generate is pressed, the remaining
  Pokémon is drawn and Generate becomes disabled; Reset is still enabled.
- AE2. **Covers R13, R16.** Given 10 draws in run 3, when Reset → Yes, run 3's CSV remains with
  10 rows, the screen is cleared, and the next draw starts run 4's CSV.
- AE3. **Covers R13.** Given a game in progress, when Reset → No, the drawn set, history panel,
  and Generate state are unchanged.
- AE4. **Covers R17.** Given 5 draws, when the app is restarted and the page reopened, the
  history panel shows the same 5 Pokémon in the same order and the next draw is row 6 of the
  same CSV.
- AE5. **Covers R6, R11.** When Generate is pressed, the history panel does not show the new
  Pokémon until the animation settles on it.

---

## Scope Boundaries

- Single machine, single browser tab; no multi-device or projector sync.
- No login or access control (runs locally).
- No in-app viewer for past games; archived CSVs are opened directly.
- No card generation or win checking — the printed cards are the source of truth.

---

## Dependencies / Assumptions

- The 24 Pokémon are those on all ten cards in `pokemon-bingo-cards.pdf`. Page 6 spells Cleffa
  as "Cleefa" (printing typo); the catalogue uses "Cleffa".
- Downloading artwork requires internet once, at setup; the running app works offline.
- Official artwork is used for a private game, not redistributed.
- The `Bingo_Generator` folder becomes a standalone git repo, initialised by the user.
