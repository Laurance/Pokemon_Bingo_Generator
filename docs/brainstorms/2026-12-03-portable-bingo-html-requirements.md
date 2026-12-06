---
date: 2026-12-03
topic: portable-bingo-html
---

# Portable Pokémon Bingo (single HTML file) — Requirements

## Summary

A build step on the Mac produces one self-contained `bingo.html`. You copy it to a Windows PC,
and a kid double-clicks it to play the same draw game in the browser. Nothing needs installing
and Windows shows no security warning. The Flask app stays as the maintainer's version.

---

## Problem Frame

The app runs only through `python app.py` on a machine with Python and Flask installed. It
needs to reach a Windows PC that may not have Python, used by a kid who can't run a terminal,
set up a venv or read console errors. A packaged `.exe` was considered. It can't be built on
the Mac, and because it's unsigned Windows would show its "Windows protected your PC" screen,
which a kid is likely to get stuck on. Everything the server does today (load the catalogue,
pick a random undrawn Pokémon, remember the current game) can be done in the browser.

---

## Key Decisions

- **One HTML file instead of an `.exe` or a bundled Python.** Opening an HTML file is the
  simplest start on Windows: no warning screen, no console window, no unzipping. It also
  works on a Mac, a tablet or from a USB stick.
- **The Flask app stays.** The maintainer keeps `python app.py` and its CSV history. The
  portable file is an extra build output, not a replacement. As a result the draw rules exist
  in both Python and JavaScript, and both must behave the same way.
- **The portable version keeps history in the browser, not in CSV files.** A file opened
  straight from disk can't write files next to itself. Browser storage keeps the current game
  across refreshes and restarts, and a download button stands in for the CSV archive.
- **The build reads the existing project files.** The portable file is generated from
  `pokemon.csv`, `images/`, the page template, the CSS and the JS. A catalogue change reaches
  the kid by rebuilding and sending the file again.

---

## Requirements

**Packaging and starting**

- R1. A single command on the maintainer's Mac produces one `bingo.html`. All images,
  styling and scripts are inside it, so it needs no other files and no network connection.
- R2. On Windows, double-clicking `bingo.html` opens the game in the default browser (Edge or
  Chrome) with no install, warning or extra step.
- R3. The build fails with a clear message if the catalogue is invalid. It applies the same
  checks the Flask app runs when it starts (missing images, bad rows).

**Gameplay parity**

- R4. The portable version looks and behaves like the Flask version: a large Generate button,
  a shuffle of about 3 seconds, the drawn Pokémon's image and name, the history panel, a reset
  that asks for confirmation, and Generate disabled while shuffling and once every Pokémon is
  drawn.
- R5. Each draw is picked uniformly at random from the Pokémon not yet drawn in the current
  game. A drawn Pokémon doesn't come up again until reset.

**Game memory**

- R6. The current game, meaning its draws in order with their times, survives page refreshes
  and closing and reopening the file in the same browser.
- R7. Reset starts a new game. Finished games are kept in the browser too, in place of the
  per-game CSV archive.
- R8. A "Download history" control saves the current game as a CSV file in the same format
  the Flask app writes (`draw,pokemon,drawn_at`).
- R9. If the stored game no longer matches the built-in catalogue, for example after a rebuild
  with a different Pokémon list, the page starts a fresh game instead of breaking.

**Maintainer workflow**

- R10. The README explains how to build the portable file and what to send.
- R11. The Flask app's behaviour and tests stay as they are.

---

## Acceptance Examples

- AE1. **Covers R2, R6.** Given a Windows PC without Python, when the kid double-clicks
  `bingo.html`, draws 5 Pokémon, closes the browser and opens the file again, then the 5 draws
  are still shown and the next draw continues from there.
- AE2. **Covers R4, R5.** Given 23 of 24 Pokémon have been drawn, when Generate is pressed, the
  shuffle lands on the last remaining Pokémon and Generate becomes disabled.
- AE3. **Covers R9.** Given a stored game that includes a Pokémon removed in a later build,
  when the new file is opened, a fresh game starts with no error.

---

## Scope Boundaries

- No `.exe`, installer, code signing or auto-update.
- No online hosting or sharing between devices. History stays on the PC and browser where it
  was played.
- No in-app editing of the Pokémon list or images. Changes go through a rebuild.
- No merging of the Python and JavaScript draw logic into one shared source.

---

## Dependencies / Assumptions

- The kid's PC has a current Edge or Chrome, which handles files opened from disk and browser
  storage without trouble.
- Embedding the 3.3 MB of images keeps the file at a few MB, which is small enough to send by
  email, chat or USB stick.
- History is saved per browser. Opening the file in another browser, or clearing browsing
  data, starts a new game. This is accepted.

---

## Outstanding Questions

### Deferred to Planning

- How the build reuses the existing template, CSS and JS: generating from them, or a separate
  standalone variant of the client script.
- Whether to add a check that the Python and JavaScript draw rules stay the same.
