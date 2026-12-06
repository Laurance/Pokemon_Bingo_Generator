---
date: 2026-12-03
topic: multi-mode-bingo
---

# Multi-mode Bingo (Pokémon, Classic, Bible) with PDF Cards — Requirements

## Summary

The app opens on a home page where you pick one of three bingo modes: Pokémon (today's game,
unchanged), Classic (American 75-ball) or Bible (shown as "coming soon" until its data
arrives). A home-page button generates any number of random cards for a chosen mode as one
PDF, one card per page, each with a card ID. The portable build takes a mode and produces
that mode's game page only.

---

## Problem Frame

The app only calls Pokémon bingo, and the cards players mark come from a PDF made outside
this project. Adding more games means more catalogues, a way to choose between them, and a
way to make the matching printed cards without a separate tool. Bible bingo is wanted, but
its list of people and images isn't ready yet, so the structure has to accept it later as
data alone.

---

## Key Decisions

- **Classic, not "Number".** The 75-ball mode is called Classic everywhere: on the home page,
  in the build command and in file names.
- **Classic uses text, not images.** Numbers are shown as text (letter and number, e.g.
  "B 12"), so no number images are stored. Nothing is added under `images/classic/` (or the
  folder is left out entirely).
- **Pokémon cards copy the Classic layout.** 5×5 with a free centre. With 24 Pokémon every
  card holds all of them, just in a different order, so line wins are the meaningful wins.
  This is accepted. A larger catalogue would make cards differ in content too.
- **PDF printing is a Flask-app feature.** The portable files stay single-mode callers for
  the kid's PC. Cards are printed by the maintainer.
- **Bible is wired up but disabled.** The tile, folder and mode exist so that adding the
  list and images later needs no new behaviour.
- **Each mode keeps its own game.** Switching modes never resets or mixes another mode's
  draws.

---

## Requirements

**Home page and modes**

- R1. The app opens on a home page with three mode choices: Pokémon, Bible and Classic.
- R2. Choosing Pokémon opens the current Pokémon game, which looks and behaves as it does
  today (Generate with shuffle, history panel, reset with confirmation).
- R3. The Bible choice is visible but disabled and labelled "coming soon" until a Bible
  catalogue exists.
- R4. Each mode's game page has a way back to the home page.
- R5. Each mode has its own current game and history. Leaving a mode and returning resumes
  that mode's game where it left off.

**Classic mode**

- R6. Classic draws from the numbers 1 to 75 using American columns: B 1–15, I 16–30,
  N 31–45, G 46–60, O 61–75.
- R7. A drawn number is shown large with its column letter (e.g. "B 12"). It is drawn as
  text, not an image file, and keeps the same shuffle, history and reset behaviour as
  Pokémon.
- R8. Each draw is uniformly random among the numbers not yet drawn in the current game.

**Images and data layout**

- R9. `images/` gets one subfolder per mode. The existing Pokémon artwork moves to
  `images/pokemon/` and an empty `images/bible/` is created. Classic needs no images.
- R10. The Pokémon catalogue and its existing game history keep working after the move. The
  current Pokémon game is not lost.

**PDF card generation**

- R11. The home page has a "Generate PDF cards" control. It asks for the mode (Pokémon or
  Classic, plus Bible once available) and how many cards to make.
- R12. It downloads one PDF that holds the requested number of cards, one card per page.
- R13. Every card is a 5×5 grid with a FREE centre square.
  - Classic: column headers B I N G O. Each column holds 5 distinct random numbers from its
    range (the N column holds 4 plus FREE).
  - Pokémon: 24 Pokémon placed randomly around the FREE centre, each shown with its picture
    and name.
- R14. Every page shows the mode and a card ID that is unique within that PDF (e.g.
  "Classic · Card 007").
- R15. No two cards in one PDF are identical.
- R16. An invalid count (empty, zero, negative, non-numeric, or above a sensible maximum) is
  refused with a clear message instead of producing a PDF.

**Portable build**

- R17. The standalone build command takes a mode and writes only that mode's game page:
  `dist/bingo_pokemon.html`, `dist/bingo_classic.html` or `dist/bingo_bible.html`.
- R18. A portable file contains no home page and no PDF generation. It behaves like today's
  `bingo.html` for its one mode, including in-browser memory and the Download history
  button.
- R19. Building Bible before its catalogue exists fails with a clear message.

**Maintainer workflow**

- R20. The README explains the modes, printing cards and the per-mode build command.

---

## Acceptance Examples

- AE1. **Covers R5.** Given a Pokémon game with 5 draws, when the user opens Classic, draws 3
  numbers, and goes back to Pokémon, then the 5 Pokémon draws are still there, and Classic
  shows its 3 draws when reopened.
- AE2. **Covers R6, R13.** Given a generated Classic card, every number in the B column is
  between 1 and 15, the N column has 4 numbers from 31–45 and FREE in the middle, and no
  number repeats on the card.
- AE3. **Covers R11, R12, R14.** Given the user asks for 30 Classic cards, a single PDF of 30
  pages downloads, with card IDs 1 to 30, one per page.
- AE4. **Covers R16.** Given the user enters 0 or "abc", no PDF downloads and a message says
  what's wrong.
- AE5. **Covers R3, R19.** Given no Bible catalogue, the Bible tile is disabled, and building
  the Bible portable file stops with an explanation.

---

## Scope Boundaries

- Bible content: the list of people and their images. They come later from the user.
- Win checking or verifying a claimed card against the draws. Card IDs are for reference
  only.
- Remembering generated cards. Each PDF is generated fresh and not stored.
- Card grid sizes other than 5×5, and other card styles or themes.
- Number images for Classic.
- PDF printing from the portable files.

---

## Dependencies / Assumptions

- Bible will follow the same shape as Pokémon (a name list with one image each). If its
  details turn out differently (e.g. text-only, or clue text), the mode may need more work.
- Card IDs restart at 1 in each PDF, so two separate print runs can both contain "Card 007".
  This is accepted for a home game.

---

## Outstanding Questions

### Deferred to Planning

- The sensible maximum card count per PDF (R16).
- Whether existing `history/` files move into per-mode subfolders, or a mode marker is added
  some other way, while keeping R10.
- How the Pokémon picture and name fit legibly in a 5×5 cell on a printed page.

---

## Sources

- docs/brainstorms/2026-12-03-portable-bingo-html-requirements.md: the current portable
  build, which R17–R18 extend.
- `pokemon.csv` (24 entries), `bingo/catalogue.py`, `scripts/build_standalone.py`.
