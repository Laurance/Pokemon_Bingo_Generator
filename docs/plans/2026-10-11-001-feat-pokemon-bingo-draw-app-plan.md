---
title: "feat: Pokémon bingo draw web app"
type: feat
status: completed
date: 2026-10-11
origin: docs/brainstorms/2026-10-11-pokemon-bingo-draw-requirements.md
---

# feat: Pokémon bingo draw web app

## Summary

Build a local Flask + Bootstrap single-page app that draws Pokémon without replacement for the
printed bingo cards, with a 3-second shuffle animation, a scrollable history panel, a confirmed
Reset, one CSV archive per game written per draw, and full resume after refresh or restart.

---

## Problem Frame

The bingo cards in `pokemon-bingo-cards.pdf` all use the same 24 Pokémon. The game host needs a
fair, visible way to call them one at a time, see what has been called, and keep a record of each
game's draw order (see origin: `docs/brainstorms/2026-10-11-pokemon-bingo-draw-requirements.md`).

---

## Requirements

Carried from the origin doc; IDs match it.

**Catalogue**
- R1. `pokemon.csv` holds name (column 1) and image path (column 2).
- R2. An images folder holds one image per Pokémon, populated with official artwork.
- R3. The app reads the catalogue from the CSV; editing CSV + images is the only change needed
  to alter the set.

**Drawing**
- R4. Large Generate button.
- R5. Uniform random draw among not-yet-drawn Pokémon; no repeats until reset.
- R6. Animation flashes images from all 24 every 0.1 s for ~3 s, then settles on the pick.
- R7. Generate is unavailable while an animation runs.
- R8. When all are drawn, Generate is disabled; only Reset remains.

**History panel**
- R9. Right-side panel lists current-game draws with name and image.
- R10. Panel scrolls independently.
- R11. New draw appears in the panel only after the animation settles.

**Reset**
- R12. Small Reset button opens a Yes/No confirmation warning the current game will be cleared.
- R13. Yes starts a new game (clears drawn set and panel, re-enables Generate); No changes nothing.

**Persistence and archive**
- R14. One CSV per game, named with sequential run number and game start date-time.
- R15. Rows: draw order number, Pokémon name, draw time.
- R16. Rows appended per draw; files of reset/unfinished games are kept.
- R17. Refresh or restart resumes the current game exactly.

**Look and feel**
- R18. Bootstrap layout: draw area left/centre, history right.

**Origin acceptance examples:** AE1 (23 drawn → last draw disables Generate), AE2 (reset after 10
keeps run file, next draw starts new run), AE3 (Reset → No changes nothing), AE4 (restart after
5 resumes, next draw is row 6 of same file), AE5 (panel withholds new draw until animation ends).

---

## Key Technical Decisions

- **Flask app factory, no database:** single user, single page; state lives in the current run
  CSV. Django/FastAPI rejected in the brainstorm (see origin).
- **Server is the source of truth for draws:** the server picks, appends to the run CSV, then
  returns the result; the browser animation is presentation only. Prevents double-draws from
  double-clicks or refreshes; a refresh mid-animation shows the draw already in history
  (accepted trade-off).
- **The current game is the run file with the highest run number:** no separate state file.
  Resume = re-read that file. Keeps a single source of truth on disk.
- **Reset creates the new run file eagerly (header only):** otherwise a restart after reset would
  resume the previous game. Cost: a reset with no subsequent draws leaves an empty run file.
- **Run file naming `run_NNN_YYYY-MM-DD_HH-MM-SS.csv`:** zero-padded run number sorts correctly
  in file browsers; run number = highest existing + 1; time = game start.
- **Cryptographic-quality randomness (`secrets` module) for the pick:** uniform, unseeded,
  not reproducible — matches "pure random".
- **Catalogue validated at startup:** missing file, empty/duplicate names, or missing image files
  fail fast with a message naming the bad row, rather than breaking mid-game.
- **Images served from a top-level `images/` folder via a dedicated route:** the folder the user
  maintains stays at the repo root, not buried under `static/`. CSV paths are repo-relative
  (`images/pikachu.png`).
- **Bootstrap 5.3 vendored under `static/vendor/`:** the page works offline at the venue.
- **Archive and local clutter git-ignored:** `history/`, `.venv/`, `.idea/`, `*.mp4`.
- **Thread lock around draw/reset:** Flask's dev server is threaded; the lock keeps
  read-pick-append atomic.

---

## High-Level Technical Design

Game lifecycle:

```mermaid
stateDiagram-v2
  [*] --> InProgress: first launch creates run 1
  InProgress --> InProgress: draw (remaining > 1)
  InProgress --> Complete: draw (last remaining)
  InProgress --> InProgress: reset (new run file)
  Complete --> InProgress: reset (new run file)
```

Generate sequence:

```mermaid
sequenceDiagram
  participant U as Host
  participant B as Browser
  participant S as Flask app
  participant F as Current run CSV
  U->>B: click Generate
  B->>B: disable Generate and Reset
  B->>S: POST draw
  S->>S: pick uniformly from remaining (locked)
  S->>F: append row and flush
  S-->>B: drawn Pokémon + state
  B->>B: flash all 24 images, 0.1 s each, ~3 s
  B->>B: show pick, prepend to history
  B->>B: re-enable Reset, and Generate unless complete
```

---

## Output Structure

```
app.py                      # entrypoint: create_app() and `python app.py`
bingo/
  __init__.py               # create_app factory
  catalogue.py              # Pokemon + Catalogue (CSV load and validation)
  game.py                   # GameStore (draw, reset, persistence, resume)
  routes.py                 # page, JSON API, images route
templates/index.html
static/css/app.css
static/js/app.js
static/vendor/bootstrap/    # bootstrap.min.css, bootstrap.bundle.min.js
images/                     # one PNG per Pokémon
history/                    # run CSVs (git-ignored, created on demand)
scripts/download_artwork.py
tests/
  conftest.py
  test_catalogue.py
  test_game.py
  test_routes.py
  test_download_artwork.py
pokemon.csv
requirements.txt
requirements-dev.txt
README.md
.gitignore
```

---

## Implementation Units

### U1. Project scaffold

**Goal:** Runnable empty Flask app with vendored Bootstrap and repo hygiene.

**Requirements:** R18 (foundation)

**Dependencies:** none

**Files:** `app.py`, `bingo/__init__.py`, `requirements.txt`, `requirements-dev.txt`,
`.gitignore`, `README.md`, `static/vendor/bootstrap/`, `tests/conftest.py`

**Approach:**
- `create_app(config)` accepts overrides for catalogue path, images dir, and history dir so tests
  use temp directories.
- `requirements.txt`: Flask 3.1; dev: pytest, pytest-cov.
- `.gitignore`: `history/`, `.venv/`, `.idea/`, `*.mp4`, `__pycache__/`, `.coverage`.
- Download Bootstrap 5.3 dist CSS and bundle JS once into `static/vendor/bootstrap/`.
- `conftest.py` fixtures: temp catalogue (a few Pokémon with tiny image files), app, client.

**Test expectation:** none -- scaffolding; exercised by later units' tests.

**Verification:** `python app.py` serves a page on localhost; pytest runs (zero tests is fine).

---

### U2. Artwork download script and catalogue CSV

**Goal:** Populate `images/` with official artwork and add the image column to `pokemon.csv`.

**Requirements:** R1, R2

**Dependencies:** U1

**Files:** `scripts/download_artwork.py`, `images/*.png`, `pokemon.csv`,
`tests/test_download_artwork.py`

**Approach:**
- For each name in `pokemon.csv`, query PokeAPI by lower-cased name, take the official-artwork
  sprite URL, save as `images/<lowercase-name>.png`.
- Rewrite `pokemon.csv` with header `name,image` and repo-relative image paths.
- Skip files that already exist (idempotent; lets the user swap images by hand).
- Standard library HTTP only; no extra dependency. Network fetch is isolated in one function so
  tests can stub it.

**Test scenarios:**
- Happy path: stubbed fetch for two names → two image files written, CSV rewritten with
  `name,image` header and `images/<name>.png` paths.
- Edge: image file already present → not re-downloaded, CSV still lists it.
- Error: API returns not-found for a name → script exits non-zero naming the Pokémon; CSV
  unchanged.

**Verification:** 24 PNGs in `images/`; `pokemon.csv` has 25 lines with two columns.

---

### U3. Catalogue loader

**Goal:** Load and validate `pokemon.csv` into an ordered set of Pokémon.

**Requirements:** R1, R3

**Dependencies:** U1

**Files:** `bingo/catalogue.py`, `tests/test_catalogue.py`

**Approach:**
- `Pokemon` (name, image path); `Catalogue` with lookup by name and the full list.
- Image paths resolved relative to the CSV's folder; existence checked at load.
- Raise a dedicated `CatalogueError` with row number and reason.

**Test scenarios:**
- Happy path: valid CSV → Pokémon in file order with resolved image paths.
- Edge: trailing blank lines and surrounding whitespace ignored.
- Error: missing file; missing `image` column; empty name; duplicate name; image file not found
  → `CatalogueError` naming the row/value.
- Integration: loading the real `pokemon.csv` yields 24 Pokémon (runs after U2).

**Verification:** tests pass; app refuses to start with a broken CSV and prints the reason.

---

### U4. Game store: draw, reset, archive, resume

**Goal:** Own game state backed by run CSVs.

**Requirements:** R5, R8, R13, R14, R15, R16, R17

**Dependencies:** U3

**Files:** `bingo/game.py`, `tests/test_game.py`

**Approach:**
- `GameStore(catalogue, history_dir, clock)`; injectable clock for deterministic file names.
- On init: find highest-numbered run file; if none, start run 1. Load its rows as the drawn
  sequence.
- `draw()`: under lock, pick uniformly from remaining via `secrets`, append
  `draw,pokemon,drawn_at` row, flush, return the draw. Raise `GameCompleteError` when none
  remain.
- `reset()`: under lock, create next run file with header only; clear in-memory drawn list.
- `state()`: run number, drawn list (in order), remaining count, complete flag.
- Corrupt current run file (unknown Pokémon, duplicate) → raise with filename; do not silently
  overwrite archive data.

**Test scenarios:**
- Happy path: fresh history dir → run 1 file created with header; one draw appends row 1.
- Happy path: 24 draws produce 24 distinct Pokémon covering the whole catalogue.
- Covers AE1. 23 drawn → next draw returns the last remaining one and `complete` is true; a
  further draw raises `GameCompleteError` and writes nothing.
- Covers AE2. 10 draws then reset → run 1 file still has 10 rows; new run 2 file has header only;
  next draw writes to run 2.
- Covers AE4. 5 draws, new `GameStore` on same dir → same 5 in order; next draw is row 6 in the
  same file.
- Edge: reset with no draws, then restart → resumes the new empty run, not the previous one.
- Edge: file name format and zero-padded run number from fixed clock; run number continues
  from highest existing file even with gaps.
- Error: current run file lists a name not in the catalogue → error naming the file.
- Randomness: over many draws from a fresh game, each Pokémon appears as first pick (loose
  chi-square or every-name-seen check) — guards against an off-by-one pool.

**Verification:** tests pass with ≥90% branch coverage on `bingo/game.py`.

---

### U5. HTTP routes

**Goal:** Expose the page, JSON API, and images.

**Requirements:** R3, R5, R8, R13, R17

**Dependencies:** U4

**Files:** `bingo/routes.py`, `bingo/__init__.py`, `tests/test_routes.py`

**Approach:**
- `GET /` renders the page with initial state (catalogue for animation + current history)
  embedded as JSON.
- `GET /api/state` returns current state.
- `POST /api/draw` returns the drawn Pokémon + state; 409 with message when complete.
- `POST /api/reset` resets and returns new state.
- `GET /images/<filename>` serves from the images dir using safe path joining.
- Local-only: app binds to 127.0.0.1 by default.

**Test scenarios:**
- Happy path: `GET /` 200 contains Generate and Reset controls and embedded state.
- Happy path: `POST /api/draw` → 200, JSON with name, image URL, draw number, remaining.
- Covers AE1. Draw until complete → final response `complete: true`; next draw → 409.
- Covers AE2. Reset via API after draws → state empty, run number incremented.
- Covers AE3. `GET /api/state` before and after no action is identical (Reset → No is
  client-only; nothing is sent).
- Edge: `GET /images/../pokemon.csv` → 404, not file contents.
- Integration: draws via API, new app instance on same history dir → `/api/state` returns the
  same history.

**Verification:** tests pass; overall `bingo/` coverage ≥90%.

---

### U6. Frontend page, animation, and docs

**Goal:** Bootstrap UI with Generate animation, history panel, and Reset modal.

**Requirements:** R4, R6, R7, R8, R9, R10, R11, R12, R13, R18

**Dependencies:** U5

**Files:** `templates/index.html`, `static/js/app.js`, `static/css/app.css`, `README.md`

**Approach:**
- Layout: Bootstrap grid; left/centre column with large display image + name and a large
  Generate button; right column history list with fixed viewport height and `overflow-y: auto`,
  newest on top.
- Small Reset button opens a Bootstrap modal: "Clear the current game? The game's history file
  stays saved." with Yes / No.
- Generate: disable both buttons → POST draw → preload done at page load → swap display image
  every 100 ms through a random order of all 24 for ~30 frames → show the pick → prepend to
  history → re-enable Reset, and Generate only if not complete.
- If draw returns 409, set complete UI state.
- On load, render history and button state from embedded state (resume).
- README: setup (venv, install), downloading artwork, running, where history files go, CSV
  format, how to swap images.

**Test expectation:** none -- browser behaviour verified manually; server contract covered in
U5.

**Verification (manual, in browser):**
- Covers AE5. History doesn't show the new Pokémon until the shuffle stops.
- Animation runs ~3 s with images changing every 0.1 s, including already-drawn ones.
- Double-clicking Generate produces one draw.
- After the 24th draw, Generate is disabled and Reset works.
- Reset → No leaves everything; Reset → Yes clears the screen and history file of the old run
  remains in `history/`.
- Refresh and server restart mid-game restore the history panel.
- History panel scrolls once it outgrows the screen.

---

## Review Follow-ups

Findings from the plan review, checked against the implementation.

| Finding | Status |
|---|---|
| U2: resolve artwork via species → default variety (Aegislash) | Done |
| U2: skip the CSV header row (`pokemon` or `name,image`) | Done |
| U1: `create_app` points Flask at root `templates/` and `static/` | Done |
| U3/U5: image paths must be inside `images/`; URL is `/images/<relative path>` | Done |
| U6: failed draw/reset shows an alert and re-enables buttons | Done |
| U6: empty game shows a "Press Generate to draw" placeholder; resume shows last pick; empty history text | Done |
| U6: "N of 24 drawn" status and an "all drawn — reset to play again" message | Done |
| U6: Esc/backdrop on the reset modal act as No; Yes styled as danger | Done (Bootstrap default) |
| U6: initial focus on No in the reset modal | Open |
| U6: pick held as the final frame; newest history entry scrolled into view and highlighted | Done |
| U6: history stacks under the draw area on narrow screens; image alt text | Done |
| U6: shorten the shuffle under `prefers-reduced-motion` | Open (optional) |

---

## Scope Boundaries

- Single machine, single tab; no live sync to other screens or devices.
- No authentication (binds to localhost).
- No in-app viewer for past runs; open CSVs directly.
- No card generation or win checking.
- No automated browser tests for the animation.

---

## Risks & Dependencies

- **PokeAPI availability/naming:** multi-form species (Aegislash) have no `/pokemon/<name>`
  entry; resolve via `/pokemon-species/<name>` and its default variety. The script fails loudly
  on any miss, and images can be dropped in by hand.
- **Artwork licensing:** official artwork is for private use at the game, not redistribution
  (see origin assumptions). Committing images to a private repo is fine; avoid a public repo.
- **Python 3.14 venv:** the user's `.venv` is on 3.14 with Flask 3.1.3 already installed; no
  known incompatibilities.
- **Repo initialisation:** the user runs `git init` and all git commands themselves.
