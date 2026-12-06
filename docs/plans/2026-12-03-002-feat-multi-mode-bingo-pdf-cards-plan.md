---
title: "feat: Multi-mode bingo (Pokémon, Classic, Bible) with PDF card generation"
type: feat
status: completed
date: 2026-12-03
origin: docs/brainstorms/2026-12-03-multi-mode-bingo-requirements.md
---

# feat: Multi-mode bingo (Pokémon, Classic, Bible) with PDF card generation

## Summary

Turn the single-catalogue Pokémon caller into a mode-aware app. A home page lists Pokémon,
Classic (75-ball, numbers generated in code) and Bible (disabled until `bible.csv` exists).
Each mode has its own game, history folder and API. A home-page form downloads N random 5×5
cards for a mode as one A4 PDF with card IDs. The standalone build takes a mode and writes
`dist/bingo_<mode>.html`.

---

## Problem Frame

Everything is hard-wired to one catalogue: `create_app` loads `pokemon.csv`, `GameStore`
writes `history/run_*.csv`, the routes serve one game at `/`, and the standalone build writes
one `dist/bingo.html`. Two more games are wanted. One is Classic, whose "catalogue" is just
1–75 grouped by letter. The other is Bible, whose data arrives later. Players also need
printable cards that match each game (see origin:
docs/brainstorms/2026-12-03-multi-mode-bingo-requirements.md).

---

## Requirements

Carried from the origin doc (R-IDs match the origin).

**Home page and modes**
- R1. Home page with Pokémon, Bible, Classic.
- R2. Pokémon game unchanged in look and behaviour.
- R3. Bible visible but disabled and marked "coming soon" until a Bible catalogue exists.
- R4. Each game page links back home.
- R5. Separate current game and history per mode. Switching modes resumes each one.

**Classic mode**
- R6. Numbers 1–75 in B/I/N/G/O columns of 15.
- R7. A drawn number is shown as large text, "B 12". There are no image files, and the
  shuffle, history and reset work the same as in Pokémon.
- R8. Each draw is uniformly random among the undrawn numbers.

**Images and data layout**
- R9. `images/pokemon/` holds the existing artwork. `images/bible/` exists. Classic has no
  images.
- R10. The Pokémon catalogue and the existing game history keep working after the move.

**PDF cards**
- R11. A home-page control takes the mode and the card count.
- R12. One PDF with one card per page.
- R13. 5×5 grid with a FREE centre. Classic uses column rules. Pokémon uses 24 entries with
  picture and name.
- R14. Every page shows the mode and a card ID that is unique within the PDF.
- R15. No two identical cards in one PDF.
- R16. Invalid counts are refused with a clear message.

**Portable build**
- R17. The build takes a mode and writes `dist/bingo_<mode>.html`.
- R18. A portable file is a single-mode game page: no home page, no PDF, browser memory and
  Download history kept.
- R19. Building Bible without its catalogue fails clearly.

**Maintainer workflow**
- R20. README covers the modes, printing cards and the per-mode build.

---

## Key Technical Decisions

- **A small mode registry is the single source of truth.** A `bingo/modes.py` module defines
  each mode with these fields:
  - id: `pokemon`, `classic`, `bible`
  - title
  - item noun used as the history CSV column
  - how its catalogue is obtained: a CSV path, or generated in code for Classic
  - whether it is available

  The app, routes, card generator and standalone build all read this registry instead of
  hard-coding Pokémon. New modes (Bible data) become a registry entry plus a CSV.
  - The history CSV column field is named `history_column`. Plain `column` means only the
    B–O letter on catalogue items.
  - CSV paths are relative to a `CATALOGUE_DIR` app-config key, defaulting to the repo root.
    It replaces `CATALOGUE_PATH`, so tests and the build can point at temporary catalogues.
- **A broken optional catalogue disables its mode instead of the app.** If a non-Pokémon
  CSV mode (Bible) fails to load at startup, the `CatalogueError` is logged and the mode is
  marked unavailable, with the reason shown on its home tile. The other modes keep working.
  A broken `pokemon.csv` still stops startup, as today. Availability is decided at app
  start, so adding `bible.csv` needs a restart, and the README says so.
- **Catalogue items gain optional images and an optional column letter.** `Pokemon` becomes a
  generic item: a name, an image (which may be none) and a column (which may be none).
  Classic items are named `"B 1"` … `"O 75"`, with no image and column `B`…`O`. The game
  store, draw logic and history CSVs already work on names alone, so the draw rules don't
  change.
- **Text-only items render as text everywhere.** When an item has no image, the stage, the
  shuffle frames and the history rows show its name in large type. This satisfies R7 with no
  number images.
- **The history CSV header column is per mode.** Pokémon keeps `draw,pokemon,drawn_at` so
  existing run files load unchanged (R10). Classic uses `draw,number,drawn_at` and Bible uses
  `draw,person,drawn_at`. `GameStore` takes the column name as a parameter.
- **History moves to `history/<mode>/`, with a one-time migration.** At startup, if
  `history/pokemon/` has no run files and `history/` has top-level `run_*.csv` files, move
  only those files (matched by the existing run-file pattern) into `history/pokemon/`. Other
  files living in `history/` (PDFs, videos) are left alone.
- **Mode-scoped URLs.** The URLs are:
  - `/` for the home page
  - `/play/<mode>` for a game page
  - `/api/<mode>/state`, `/api/<mode>/draw` and `/api/<mode>/reset` for the game API
  - `/cards.pdf` for card PDFs (GET with `mode` and `count`)

  `/images/<path>` stays rooted at `images/`. On page and API routes, an unknown or
  unavailable mode returns 404. `/cards.pdf` instead returns 400 with JSON `{error}` for every
  invalid request, including a bad mode, so the home page can always show the message. The
  existing cross-site POST guard covers the new POST routes unchanged. GET for the PDF is
  safe because it changes no state.
- **PDFs are generated server-side with `fpdf2`.** `fpdf2` is pure Python and handles PNG
  artwork with transparency (via Pillow, which it depends on). Its built-in Helvetica covers
  "é" in "Pokémon", so no font files are needed. A4 portrait. PDF generation exists only in
  the Flask app (origin key decision), so nothing needs to run in the browser.
- **Card generation is a pure module separate from PDF drawing.** `bingo/cards.py` turns a
  mode's catalogue plus a random source into a list of card grids. `bingo/card_pdf.py` draws
  grids to PDF bytes. This keeps the rules (R13, R15, R16) testable without parsing PDFs.
- **Cards are made from columns, not from bare shuffling.** Classic picks 5 distinct numbers
  per column (4 in N). Pokémon and Bible sample 24 of the catalogue entries and shuffle them
  into the non-centre cells. A catalogue with fewer than 24 entries can't fill a card, so
  generation is refused with a message.
- **Uniqueness is checked by retry.** Keep a set of card signatures and regenerate on a
  collision. With 500 cards at most, collisions are astronomically rare for both Classic and
  a 24-entry catalogue. A retry ceiling turns a pathological case into a clear error, not a
  hang.
- **The count is limited to 1–500.** The browser form checks the range and the server
  re-checks it. An invalid value gets a 400 with a plain-language message, which the home
  page shows instead of downloading (R16).
- **Card IDs are padded and restart at 1 in each PDF.** The footer reads
  "<Mode> · Card <id>", with the ID padded to the width of the count: "Card 01" to "Card 30"
  for 30 cards, "Card 1" to "Card 3" for 3. They are not stored (origin scope).
- **The standalone build requires `--mode`.** The default output is
  `dist/bingo_<mode>.html`. The old `dist/bingo.html` default goes away (user decision).
- **Browser storage keys stay compatible.** The Pokémon portable page keeps the
  `pokemon-bingo:v1` key so the game already on the kid's PC continues after a rebuild. Other
  modes use `bingo:<mode>:v1`. The key is passed into the page data so `app.js` stays
  generic.
- **One game template, parametrised.** `templates/index.html` becomes `templates/game.html`,
  with the title, home link (Flask only) and item kind passed in. Page data keeps `mode`
  meaning `server` or `standalone`. The game is passed as a separate `game_mode` key. A new
  `templates/home.html` holds the mode tiles and the card form. The standalone render uses
  `game.html` with `standalone=True`, so the home link and PDF form never appear there
  (R18).

---

## High-Level Technical Design

How a mode flows through the system. This is a component diagram; the prose above is
authoritative.

```mermaid
flowchart TB
  REG[Mode registry\npokemon / classic / bible] --> CAT[Catalogue per mode\nCSV or generated 1-75]
  CAT --> STORE[GameStore per mode\nhistory/<mode>/run_*.csv]
  CAT --> CARDS[Card generator\ngrids + IDs]
  CARDS --> PDF[PDF renderer\nA4, one card per page]
  STORE --> API[/api/<mode>/...]
  REG --> HOME[Home page\ntiles + card form]
  HOME -->|play| GAME[game.html + app.js]
  HOME -->|GET /cards.pdf| PDF
  API --> GAME
  CAT --> BUILD[build_standalone --mode]
  BUILD --> OUT[dist/bingo_<mode>.html\ngame.html + local-game.js]
```

Card layout for each mode (directional):

```text
Classic                      Pokémon / Bible
 B   I   N   G   O
 3  22  41  50  70           [img] [img] [img] [img] [img]
 9  17  33  58  66           name  name  name  name  name
14  26 FREE 47  62           ...         FREE        ...
 1  30  44  55  75
 7  19  38  60  61
          Classic · Card 007            Pokémon · Card 012
```

---

## Implementation Units

### U1. Move Pokémon artwork into images/pokemon/

**Goal:** Folder layout per mode (R9) without breaking the Pokémon catalogue (R10).

**Requirements:** R9, R10

**Dependencies:** none

**Files:**
- Move `images/*.png` to `images/pokemon/` (git move)
- Create `images/bible/.gitkeep`
- Modify `pokemon.csv` (image paths become `images/pokemon/<name>.png`)
- Modify `scripts/download_artwork.py` (default images dir becomes `images/pokemon`)
- Modify `tests/test_download_artwork.py` if it asserts the default folder

**Approach:** A pure move. `IMAGES_DIR` stays `images/`, so the existing "image must be
inside IMAGES_DIR" check still passes and `/images/pokemon/<file>` is served by the current
route.

**Patterns to follow:** existing CSV-relative image resolution in `bingo/catalogue.py`.

**Test scenarios:**
- Happy path: `load_catalogue(pokemon.csv)` on the real repo loads all 24 entries and every
  image resolves under `images/pokemon/`.
- `download_artwork.py` with default arguments targets `images/pokemon/`.

**Verification:** the existing test suite passes, and `python app.py` (before U4) still shows
the artwork.

---

### U2. Mode registry, generic catalogue items and the Classic catalogue

**Goal:** One registry that describes every mode, plus a catalogue type that can hold
text-only items with a column letter.

**Requirements:** R3, R6, R9, R19 (availability), groundwork for R5 and R13

**Dependencies:** U1

**Files:**
- Create `bingo/modes.py`
- Modify `bingo/catalogue.py` (generic item with optional `image` and `column`; error
  wording no longer Pokémon-specific where shared; keep a `Pokemon` alias only if tests
  need it)
- Create `tests/test_modes.py`
- Modify `tests/test_catalogue.py`

**Approach:**
- The registry entries are:
  - pokemon: `pokemon.csv`, column `pokemon`
  - classic: generated, column `number`
  - bible: `bible.csv`, column `person`
- A mode is available when its catalogue source exists. Classic is always available.
- `load_mode_catalogue(mode)` either loads the CSV or builds the 75 Classic items: name
  `"<letter> <n>"`, column letter, no image.
- Unknown mode ids raise a clear error that routes and the build can turn into 404 or "Cannot
  build".
- Catalogue loading and availability take the catalogue directory as an argument
  (`CATALOGUE_DIR` in the app, a `--catalogue-dir` default of the repo root in the build).
- An invalid Bible CSV makes Bible unavailable with its error message. It does not raise.

**Patterns to follow:** `CatalogueError` style and messages in `bingo/catalogue.py`.

**Test scenarios:**
- Classic catalogue has 75 items. "B 1" and "B 15" are in column B, "I 16" in I, "N 31"–"N 45"
  in N, "O 75" in O. Names are unique and none has an image.
- Bible is unavailable when `bible.csv` is missing and available once a valid one exists
  (use tmp_path fixtures).
- A malformed `bible.csv` (bad header, missing image) leaves Bible unavailable with the
  error as its reason. Pokémon and Classic still load.
- Pokémon is available when the CSV exists, and the loaded items carry image paths with no
  column.
- Asking for an unknown mode id raises the registry error.

**Verification:** the registry tests pass, and the existing catalogue tests pass with the
generic item.

---

### U3. Per-mode GameStore and history migration

**Goal:** Separate games per mode with per-mode history folders, without losing the current
Pokémon game.

**Requirements:** R5, R8, R10

**Dependencies:** U2

**Files:**
- Modify `bingo/game.py` (header column parameter; error text not Pokémon-specific)
- Modify `bingo/__init__.py` (one store per available mode under `HISTORY_DIR/<mode>`; run
  the migration first)
- Modify `tests/test_game.py`
- Modify `tests/conftest.py` (fixtures for a multi-mode app config)

**Approach:**
- `GameStore(catalogue, history_dir, column="pokemon")`, fed from the registry's
  `history_column`.
- The existing "image must be inside IMAGES_DIR" check skips items with no image. The header becomes
  `["draw", column, "drawn_at"]`, and loading validates against it.
- The migration in app creation runs once, before the stores are built. It moves top-level
  `run_*.csv` files that match `RUN_FILE_RE` into `history/pokemon/`, only if that folder has
  no run files yet. It is idempotent.
- `secrets.choice` already gives a uniform draw (R8). It is reused as-is for Classic.

**Patterns to follow:** existing `RUN_FILE_RE`, `_latest_run` and the `RunFileError`
messages.

**Test scenarios:**
- Happy path: a Classic store writes `draw,number,drawn_at`, and draws never repeat across 75
  draws. The 76th raises `GameCompleteError`.
- Two stores for different modes in sibling folders don't see each other's runs. Covers AE1.
- Migration: run files in the top-level `history/` move to `history/pokemon/`, and the
  Pokémon store resumes the highest run with its draws intact.
- Migration leaves non-run files (e.g. `pokemon-bingo-cards.pdf`) in place.
- Migration is a no-op when `history/pokemon/` already has runs, or when there is nothing to
  move.
- Error path: a Classic run file with a `pokemon` header raises `RunFileError` naming the
  file.

**Verification:** the game tests pass, and a copy of today's `history/` folder resumes
correctly after app start.

---

### U4. Mode-aware routes, home page and generic game page

**Goal:** Home page with tiles, per-mode game pages and APIs, and a client that renders
image or text items.

**Requirements:** R1, R2, R3, R4, R5, R7

**Dependencies:** U3

**Files:**
- Modify `bingo/routes.py`
- Create `templates/home.html`
- Rename `templates/index.html` to `templates/game.html` and parametrise it (title, mode,
  home link when not standalone)
- Modify `static/js/app.js` (API base from page data; text rendering for items without an
  image; storage key from page data)
- Modify `static/css/app.css` (text stage and number styles, home tiles)
- Modify `tests/test_routes.py`

**Approach:**
- `index` renders `home.html` with the registry (availability drives the disabled "coming
  soon" Bible tile).
- `play(mode)` renders `game.html`, or 404 for an unknown or unavailable mode.
- The API routes take `<mode>` and look up that mode's store.
- The page data gains `game_mode`, `api_base`, `title`, `storage_key` and
  `history_column`. `mode` keeps its server/standalone meaning.
- The Bible tile, when unavailable, is a non-link element with `aria-disabled="true"` and
  visible "coming soon" text (or the load error), so it can't be clicked or focused into a
  404.
- In `app.js`:
  - `serverSource` posts to `${api_base}/draw` and `${api_base}/reset`.
  - `showStage` and `historyItem` branch on whether the item has an image: no image means a
    large text label and no `<img>`.
  - Image preloading skips text items.
- The shuffle draws frames from the catalogue for both kinds.

**Patterns to follow:** the existing `_pokemon_json` and `_state_json` serializers (rename
them generically). The existing Bootstrap card layout.

**Test scenarios:**
- `GET /` lists Pokémon and Classic as links. Bible is shown disabled with "coming soon"
  when no `bible.csv` exists, and it is not an `<a>` element. Covers AE5.
- With a malformed `bible.csv`, `GET /` still returns 200 and shows the Bible tile
  disabled.
- `GET /play/pokemon` and `/play/classic` return 200 with the mode title and a link to `/`.
  `GET /play/bible` without a catalogue and `/play/nope` both return 404.
- `POST /api/classic/draw` returns a draw whose name matches `^[BINGO] \d+$` and an image of
  null. `/api/pokemon/state` is unaffected by Classic draws. Covers AE1.
- `POST /api/classic/draw` from a foreign Origin returns 403 (existing guard).
- Pokémon page data still includes image URLs under `/images/pokemon/`.
- JS (`tests/js/`): if logic is extracted, a text item renders without an image element.
  Otherwise this is covered by manual browser verification.

**Verification:** route tests pass. In the browser, both modes play, history is separate,
and the Pokémon page looks as it does today apart from the home link.

---

### U5. Card generation rules

**Goal:** Pure, testable card generation for every mode with a catalogue.

**Requirements:** R13, R14, R15, R16

**Dependencies:** U2

**Files:**
- Create `bingo/cards.py`
- Create `tests/test_cards.py`

**Approach:**
- `generate_cards(mode, catalogue, count, rng)` returns cards. Each card has a card number
  and a 5×5 grid of items or FREE, with FREE at the centre.
- Classic picks per column with `rng.sample`, 4 for N plus FREE. Columns are ordered
  ascending top to bottom, which is the common convention and easier to scan.
- Image catalogues use `rng.sample(items, 24)` placed row-major around the centre.
- The signature is the tuple of cell names. On a duplicate, regenerate, with a retry ceiling
  that then raises.
- `validate_count` accepts integers from 1 to 500 and raises `CardRequestError` with a
  user-facing message otherwise.
- The mode is unavailable, or its catalogue has fewer than 24 entries, raises
  `CardRequestError`.
- `rng` defaults to `secrets.SystemRandom()`. Tests pass a seeded `random.Random`.

**Test scenarios:**
- Classic: every cell in column B is in 1–15, I in 16–30, and so on. The centre is FREE. N
  has exactly 4 numbers. There are no repeats within a card. Covers AE2.
- Pokémon with 24 entries: every card contains all 24 exactly once and FREE at the centre.
- Pokémon with more than 24 entries (fixture with 30): each card has 24 distinct entries
  from the catalogue.
- Count 30 gives 30 cards numbered 1–30 with pairwise different signatures. Covers AE3.
- `validate_count` rejects "", "abc", "0", "-3", "2.5" and "501", and accepts "1" and "500".
  Covers AE4.
- A catalogue of 23 entries is refused with a message naming the 24-entry requirement.
- A forced-collision rng (always the same card) hits the retry ceiling and raises rather
  than looping forever.

**Verification:** the card tests pass, and generation for 500 Classic cards is effectively
instant.

---

### U6. PDF rendering and the card download endpoint

**Goal:** Turn the generated cards into one A4 PDF and expose it from the home page.

**Requirements:** R11, R12, R13, R14, R16

**Dependencies:** U4, U5

**Files:**
- Modify `requirements.txt` (add `fpdf2`)
- Create `bingo/card_pdf.py`
- Modify `bingo/routes.py` (`GET /cards.pdf`)
- Modify `templates/home.html` (form: mode select over the available modes, count input
  with min 1 and max 500, Generate PDF button, error box)
- Create `static/js/home.js` (fetch the PDF, download the blob, show the server message on
  400)
- Create `tests/test_card_pdf.py`
- Modify `tests/test_routes.py`

**Approach:**
- One page per card. The title is "<Mode> Bingo". Classic gets a B-I-N-G-O header row. The
  grid has square cells sized to the page width with margins. The footer is
  "<Mode> · Card <id>", padded as in Key Technical Decisions.
- Image cells: the picture fits the top of the cell, keeping its aspect ratio, with the name
  in small bold text underneath. Long names are shrunk to fit.
- Classic cells: the number is centred in large type.
- FREE cell: shaded with the word "FREE".
- The route validates through `validate_count` and the mode lookup. Any invalid request,
  including an unknown or unavailable mode, returns 400 with a JSON `{error}`.
- Form behaviour in `home.js`:
  - The mode and count fields have labels.
  - During the fetch, the button is disabled and reads "Generating…", which prevents double
    submits.
  - On success, a short "Downloaded <filename>" line appears.
  - A 400 shows the server's message.
  - A network failure, or a non-JSON failure, shows "Couldn't make the PDF — please try
    again".
  - Messages go in one `aria-live` box, which is cleared on the next submit. On success it returns `application/pdf` with filename
  `<mode>-bingo-cards-<count>.pdf`.

**Patterns to follow:** download handling in `app.js` (`downloadHistory`). The JSON error
shape from the existing API routes.

**Test scenarios:**
- `render_pdf` for 3 Classic cards returns bytes starting with `%PDF`. A page count of 3 can
  be read back (fpdf2 page count before output, or by counting `/Type /Page` objects).
- Pokémon cards render with the real PNG artwork fixture without errors (use a tiny valid PNG
  in the fixture, since today's fixture bytes are fake).
- The extracted text of the PDF includes "Card 1" through "Card 3" and "FREE" (if text
  extraction is impractical, assert on the card data passed to the renderer instead).
  Covers AE3.
- `GET /cards.pdf?mode=classic&count=2` returns 200, `application/pdf`, and an attachment
  filename.
- `count=0`, `count=abc` and `count=501` return 400 with a readable message. Covers AE4.
- `mode=bible` without a catalogue and `mode=nope` return 400 with a message.

**Verification:** a 30-card Classic PDF and a 10-card Pokémon PDF open in Preview, print
legibly on A4, and show the card IDs.

---

### U7. Per-mode standalone build

**Goal:** `python scripts/build_standalone.py --mode <mode>` produces a single-mode game page.

**Requirements:** R17, R18, R19

**Dependencies:** U2, U4

**Files:**
- Modify `scripts/build_standalone.py`
- Modify `tests/test_build_standalone.py`

**Approach:**
- `--mode` is required, with choices from the registry. `--csv` overrides the catalogue path
  for image modes. `--out` defaults to `dist/bingo_<mode>.html`.
- Classic items embed with `image: null`.
- Render `game.html` with `standalone=True`, `game_mode`, the mode title, `history_column`,
  and the storage key (`pokemon-bingo:v1` for Pokémon, `bingo:<mode>:v1` otherwise).
- An unavailable mode fails with "Cannot build: …" and exit code 1.

**Patterns to follow:** the existing build/render split and atomic write.

**Test scenarios:**
- `--mode pokemon` embeds data URIs as today, writes `bingo_pokemon.html`, has no home link
  or card form, and uses storage key `pokemon-bingo:v1`.
- `--mode classic` embeds 75 items with null images. The file contains no `data:image`, and
  the storage key is `bingo:classic:v1`.
- `--mode bible` without `bible.csv` returns exit 1 with a message, and no file is written.
  Covers AE5.
- No `--mode` gives an argparse usage error.
- The existing "fully offline" assertion holds for both built modes.

**Verification:** the build tests pass. The built Classic file opens from disk, plays and
survives a refresh.

---

### U8. README and local-game header support

**Goal:** Document the new workflow, and make the browser CSV export use the mode's column.

**Requirements:** R18, R20

**Dependencies:** U7

**Files:**
- Modify `static/js/local-game.js` (`toCsv` takes the column name, defaulting to `pokemon`)
- Modify `static/js/app.js` (pass the column from page data)
- Modify `tests/js/local-game.test.mjs`
- Modify `README.md`

**Approach:** The stored draw field stays `pokemon` internally, so existing browser data
keeps loading. Only the exported CSV header changes per mode. The README covers the home page
and modes, printing cards (count limits, A4, card IDs), the `--mode` build with the new file
names, the images folder layout, the history folder layout and migration, and adding Bible
later via `bible.csv` plus `images/bible/`.

**Test scenarios:**
- `toCsv(data, "number")` writes the header `draw,number,drawn_at`. The default still writes
  `draw,pokemon,drawn_at`.
- Data stored under the old Pokémon key still loads (the existing tests keep passing).

**Verification:** the JS tests pass, the README steps work as written from a clean
checkout, and Download history in a built Classic file writes a `draw,number,drawn_at` CSV.

---

## Scope Boundaries

- Bible content (people list, images, `bible.csv`) is out of scope. Only the wiring and the
  disabled tile are built (see origin).
- No win checking, no stored or verifiable cards, and no grid sizes other than 5×5.
- No number images for Classic. No PDF generation in the portable files.

### Deferred to Follow-Up Work

- Bible catalogue once the user provides the details. It is expected to be a `bible.csv`
  plus `images/bible/`, needing no code changes if it follows the name+image shape.
- A shared JS module for card generation, if printing from portable files is ever wanted.

---

## System-Wide Impact

- **Existing data:** the Pokémon history files move folders on first start. The kid's
  browser game is kept through an unchanged storage key.
- **Maintainer commands:** `build_standalone.py` without `--mode` now errors, and
  `dist/bingo.html` is no longer produced. The README is updated (U8).
- **Dependencies:** `fpdf2` (and through it Pillow, fontTools, defusedxml) is added to
  `requirements.txt`. It is pure Python apart from Pillow's wheels, which are available on
  macOS.

---

## Risks & Dependencies

| Risk | Mitigation |
|---|---|
| History migration moves the wrong files or loses a game | Move only files matching `RUN_FILE_RE`. Never overwrite. Skip when the target already has runs. Tests on a copy of the real layout. |
| Pokémon name plus picture are illegible in a 5×5 A4 cell (about 36 mm) | Fit the image to the cell with a shrink-to-fit name. Verify by printing in U6. Fall back to dropping the name to a smaller size. |
| PNG transparency or palette quirks in the artwork break fpdf2 | Render the full real catalogue once in a test or manual check in U6. Pillow handles the conversion. |
| `app.js` changes regress the Pokémon page | Keep the image path unchanged. Add the text branch only when `image` is null. Check the Pokémon page in the browser manually. |

---

## Sources

- `bingo/game.py`: `HEADER`, `RUN_FILE_RE`, `GameStore` (history format and resume logic).
- `bingo/routes.py`: JSON serializers and the cross-site POST guard.
- `scripts/build_standalone.py`: render/build split and asset inlining.
- `static/js/app.js`: `serverSource` / `localSource` and the storage key `pokemon-bingo:v1`.
- Prior plan: docs/plans/2026-12-03-001-feat-portable-bingo-html-plan.md.
