---
title: "feat: Portable single-file bingo.html"
type: feat
status: completed
date: 2026-12-03
origin: docs/brainstorms/2026-12-03-portable-bingo-html-requirements.md
---

# feat: Portable single-file bingo.html

## Summary

Add a build script that turns the existing catalogue, images, template, CSS and JS into one
self-contained `dist/bingo.html`. The page plays the same game entirely in the browser and keeps
the game in browser storage. It can download the current game as CSV. The Flask app and its UI
keep working. The shared page script gets one swappable "game source": the server for Flask, the
browser for the portable file.

---

## Problem Frame

The game only runs through `python app.py` with Flask installed. It needs to reach a Windows PC
without Python, where a kid starts it by double-clicking. A packaged `.exe` was ruled out: it
can't be built on the Mac, and Windows warns about unsigned apps (see origin:
`docs/brainstorms/2026-12-03-portable-bingo-html-requirements.md`).

---

## Requirements

Carried from the origin doc. The IDs match it.

**Packaging and starting**
- R1. One command on the Mac produces a single `bingo.html` that includes all images, styling
  and scripts. It makes no network requests and needs no other files.
- R2. Double-clicking it on Windows opens the game in Edge or Chrome with no install or warning.
- R3. The build fails with a clear message if the catalogue is invalid, using the Flask app's
  checks.

**Gameplay parity**
- R4. The look and behaviour match Flask: Generate, the 3 s shuffle, the stage, history,
  confirmed reset, and Generate disabled while busy or when the game is complete.
- R5. Each draw is uniformly random among the Pokémon not yet drawn, with no repeats until reset.

**Game memory**
- R6. The current game survives a refresh and closing and reopening the file in the same browser.
- R7. Reset starts a new game. Finished games are kept in the browser.
- R8. "Download history" saves the current game as CSV with the header `draw,pokemon,drawn_at`.
- R9. If the stored game doesn't match the built-in catalogue, a fresh game starts with no error.

**Maintainer workflow**
- R10. The README documents how to build the file and what to send.
- R11. The Flask app's behaviour and tests are unchanged.

**Origin acceptance examples:** AE1 (draws survive reopening on a PC without Python), AE2 (the
last Pokémon is drawn, then Generate is disabled), AE3 (a stale stored game leads to a fresh
game).

---

## Key Technical Decisions

- **One page script with two game sources.** `static/js/app.js` keeps all the UI code
  (shuffle, stage, history, buttons, modal). Only the calls that fetch state, draw and reset go
  through a source object. The server source wraps today's `fetch` calls. The local source runs
  the draw rules in the browser. The page picks the source from a `mode` field in the embedded
  `bingo-data` JSON. This keeps the UI in one place, so only the draw rules are duplicated
  across languages, which the origin accepts.
- **The in-browser draw rules live in a pure module.** `static/js/local-game.js` holds them
  with no DOM or storage access, so Node can test them directly. A thin storage layer around it
  in `app.js` handles saving.
- **The build reuses the Flask template and catalogue validation.** `scripts/build_standalone.py`
  loads `pokemon.csv` through `bingo.catalogue.load_catalogue`, which gives R3 for free. It
  renders `templates/index.html` with plain Jinja and a `standalone` flag. In the standalone
  branch the template inlines the CSS and JS instead of linking to them. It does not call
  `create_app`, which would create a `history/` folder as a side effect.
- **Images are embedded once, as base64 data URIs in the catalogue JSON.** Stored draws keep
  only the Pokémon name, and the page looks up the image from the catalogue. This keeps the file
  around 5 MB (3.3 MB of PNGs plus base64 overhead) and makes R9's check a name lookup.
- **Browser storage is read and written on every action.** Each draw or reset reads the saved
  game, applies the change and writes it back. Two open copies of the page therefore can't both
  draw from stale state and repeat a Pokémon.
- **Drawing matches the Python rules.** The pick is uniform over the remaining Pokémon using
  `crypto.getRandomValues`, mirroring `secrets.choice`. `drawn_at` uses the same local
  `YYYY-MM-DDTHH:MM:SS` format as `datetime.isoformat(timespec="seconds")`, so downloaded CSVs
  match the Flask ones.
- **Download covers the current game only.** Finished games are kept in storage (R7) with no
  viewer yet. This was confirmed at plan scoping.
- **JavaScript tests use Node's built-in `node:test` runner** with no npm dependencies. A pytest
  wrapper runs them and skips when `node` isn't installed, so `pytest` stays the single command.
- **The build output goes to `dist/`, which git ignores.** It is a generated artifact.

---

## High-Level Technical Design

```mermaid
flowchart TB
  CSV[pokemon.csv + images/] --> B[scripts/build_standalone.py]
  T[templates/index.html] --> B
  S[static css + js + bootstrap] --> B
  B -->|inline everything, mode=standalone| H[dist/bingo.html]
  T --> F[Flask app, mode=server]
  subgraph page [static/js/app.js - shared UI]
    UI[shuffle / stage / history / buttons] --> SRC{game source}
  end
  SRC -->|mode=server| API[fetch /api/state, /api/draw, /api/reset]
  SRC -->|mode=standalone| LG[local-game.js rules + browser storage]
```

Stored shape, as a rough sketch rather than a fixed schema: one versioned key holding
`{ version, current: { run, started_at, draws: [{number, pokemon, drawn_at}] }, past: [...] }`.
The local source turns it into the same `state` object shape the server returns today, so the
UI code doesn't change.

---

## Implementation Units

### U1. In-browser game rules module

**Goal:** Pure JS rules for a game played in the browser, matching `bingo/game.py`.

**Requirements:** R5, R7, R8, R9

**Dependencies:** none

**Files:**
- Create `static/js/local-game.js`
- Create `tests/js/local-game.test.mjs`
- Create `tests/test_js.py` (pytest wrapper that runs `node --test tests/js`, skipped when `node`
  is missing)

**Approach:**
- Functions take the stored data, the catalogue names, and injected `random` and `now` sources.
  Each returns new data plus the UI `state` object (`run`, `draws`, `remaining`, `total`,
  `complete`).
- Operations: load or validate (start a fresh game when stored data is missing, malformed, from
  an unknown version, or names a Pokémon not in the catalogue), draw, reset (archive the current
  game to `past` and start run+1), and export the current game to CSV.
- CSV output escapes names properly and has no BOM.
- Loads as a plain browser script with no bundler. Expose it on a single global and also
  support `import` from Node tests (for example, a small UMD-style footer).

**Patterns to follow:** `bingo/game.py` (`GameStore.draw`, `reset`, `_load` validation),
`tests/test_game.py` scenarios.

**Test scenarios:**
- Empty storage leads to run 1 with no draws, `remaining` equal to the catalogue size, and
  `complete` false.
- Drawing four times from a four-name catalogue picks each name exactly once. The next draw is
  refused, and `complete` is true. (Covers AE2.)
- With an injected `random`, the pick is taken from the remaining names only, never from names
  already drawn.
- Draw numbers are 1..n in order, and `drawn_at` matches `YYYY-MM-DDTHH:MM:SS` from the
  injected clock.
- Reset moves the current game into `past` and starts run+1 with no draws. A second reset
  increments again.
- A stored game that names a Pokémon not in the catalogue leads to a fresh game with no error.
  The old game is kept in `past`. (Covers AE3.)
- Malformed stored JSON, a wrong version, a duplicate name, or out-of-order numbers all lead to
  a fresh game.
- CSV export for two draws gives exactly a header line plus two rows in `draw,pokemon,drawn_at`
  order. A name containing a comma is quoted.

**Verification:** `pytest` runs the Node tests and they pass. On a machine without Node they
are reported as skipped.

---

### U2. Game source in the shared page script and template

**Goal:** `app.js` drives the UI through a server source or a local source, and the template
can render either mode.

**Requirements:** R4, R6, R8, R11

**Dependencies:** U1

**Files:**
- Modify `static/js/app.js`
- Modify `templates/index.html`
- Modify `static/css/app.css` (only if the download button needs styling)
- Modify `bingo/routes.py` (pass `mode: "server"` in the embedded data)
- Test `tests/test_routes.py`

**Approach:**
- Move `post("/api/draw")` and `post("/api/reset")` and the 409 handling behind a server
  source. The behaviour and error messages stay exactly as they are.
- The local source uses U1 with `localStorage` under one namespaced key. If storage is
  unavailable or throws (private mode, quota), it keeps the game in memory and shows a
  non-blocking notice that the game won't be remembered.
- The shuffle runs after the pick in both modes, as it does today.
- Template: add a `{% if standalone %}` branch that inlines the Bootstrap CSS, `app.css`, the
  Bootstrap bundle, `local-game.js` and `app.js` in `<style>`/`<script>` tags, and leaves the
  existing `url_for` links in the other branch. Add a "Download history" button, rendered only
  in standalone mode. In standalone mode the reset modal says the previous game stays saved in
  this browser instead of mentioning a history file.
- Load `local-game.js` only in standalone mode, so the Flask page loads nothing new.

**Patterns to follow:** the existing `render*` functions and `busy` handling in
`static/js/app.js`.

**Test scenarios:**
- The Flask index page still renders and its embedded data includes `mode` set to `server`.
- The Flask index page links `/static/...` assets and has no Download history button.
- All existing route and game tests pass unchanged (R11).
- Manual check in the built file: draw, refresh and see the same draws, close and reopen the
  browser and see the same draws, then Download history saves a CSV. (Covers AE1.)

**Verification:** The Flask app behaves as before in a browser, and existing tests are green.

---

### U3. Standalone build script

**Goal:** One command writes `dist/bingo.html`, or fails clearly on a bad catalogue.

**Requirements:** R1, R2, R3

**Dependencies:** U2

**Files:**
- Create `scripts/build_standalone.py`
- Test `tests/test_build_standalone.py`
- Modify `.gitignore` (add `dist/`)

**Approach:**
- Load the catalogue with `load_catalogue`. On `CatalogueError`, exit non-zero and print the
  message, mirroring `app.py`'s "Cannot start" handling.
- Turn each image into a `data:` URI with the MIME type taken from its file extension (png,
  jpg/jpeg, gif, webp, svg). Reject unknown extensions with a clear message.
- Render the template with Jinja's `FileSystemLoader`, passing `standalone=True`, the inlined
  asset text, and the embedded data (`mode: "standalone"` plus the catalogue). Use the same
  `tojson` filter Flask uses so `<`, `>` and `&` are escaped safely in the JSON block.
- Guard inlined scripts against a literal `</script` sequence by escaping it, and assert it in
  tests.
- Accept optional output and catalogue paths (defaulting to `dist/bingo.html` and `pokemon.csv`)
  so tests can use `tmp_path`. Print the output path and file size when done.

**Patterns to follow:** `scripts/download_artwork.py` for script structure and its tests in
`tests/test_download_artwork.py`, and the `catalogue_path` fixture in `tests/conftest.py`.

**Test scenarios:**
- Building from the fixture catalogue writes one HTML file that contains every Pokémon name and
  one `data:image/png;base64,` URI per Pokémon.
- The output contains no `/static/`, `/images/` or `http` asset references in `src` or `href`
  attributes, so it is fully offline (R1).
- The embedded JSON has `mode` set to `standalone`, and the `local-game` code and Download
  history button are present.
- The inlined script bodies never contain a raw `</script` before their real closing tag.
- A catalogue with a missing image or a duplicate name makes the build exit non-zero with the
  catalogue error message, and no output file is written.
- An image with an unsupported extension fails with a message naming the file.
- Building twice overwrites the output without error.

**Verification:** Running the script on the real catalogue produces a file of about 5 MB.
Opening it from Finder by double-click shows the game with no network activity in devtools.

---

### U4. README and handoff docs

**Goal:** Explain how to build and share the portable file.

**Requirements:** R10

**Dependencies:** U3

**Files:**
- Modify `README.md`

**Approach:** Add a "Play on another computer (no Python)" section covering the build command,
where the output lands, sending only that one file, double-clicking to play, and the limits:
history stays in that browser on that PC, clearing browsing data starts a new game, and changing
Pokémon means rebuilding and resending. Also mention `node` as an optional dev tool for the JS
tests.

**Test expectation:** none, documentation only.

**Verification:** A reader can build and share the file using only the README.

---

## Scope Boundaries

- No `.exe`, installer, code signing or auto-update (origin).
- No online hosting or syncing history between devices (origin).
- No in-app editing of the catalogue. Changes go through a rebuild (origin).
- No shared source of truth for the Python and JS draw rules (origin).

### Deferred to Follow-Up Work

- A viewer or downloader for past games stored in the browser.
- Live sync between two open tabs. Each action re-reads storage, so duplicates are prevented,
  but the second tab only updates its display on its next action or refresh.
- Image downscaling to shrink the file if size ever matters.

---

## Risks & Dependencies

- **Browser storage for files opened from disk.** Chromium browsers (Edge, Chrome) keep
  `localStorage` for `file://` pages across restarts. Firefox can treat each file path as its
  own origin, so moving the file there may start a fresh game. This is acceptable because the
  origin targets Edge and Chrome. The in-memory fallback covers browsers that block storage.
- **Draw rules drift between Python and JS.** The JS tests mirror the Python game tests
  scenario for scenario, which keeps this visible.
- **Email size limits.** About 5 MB fits most mail and chat apps. Image downscaling is deferred
  if it becomes a problem.

---

## Sources & Research

- `bingo/game.py`, `bingo/catalogue.py`, `bingo/routes.py`, `static/js/app.js`,
  `templates/index.html`. The existing behaviour is the parity target.
- `static/css/app.css` has no `url()` references, so inlining it needs no asset rewriting.
- Node 20 is available on the maintainer's Mac, so the built-in `node:test` runner needs no
  npm install.
