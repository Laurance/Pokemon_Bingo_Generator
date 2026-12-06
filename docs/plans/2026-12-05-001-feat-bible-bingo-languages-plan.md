---
title: "feat: Bible bingo in English, Romanian and Spanish"
type: feat
status: completed
date: 2026-12-05
---

# feat: Bible bingo in English, Romanian and Spanish

## Summary

Bible bingo currently has English names only. This plan makes it playable in three languages:
English, Română and Español. Each language is a separate game, with its own draws, history files
and saved browser game. They all share the same 119 people and pictures. Only the people's names
are translated. Buttons and headings stay in English.

- **Home page:** clicking the Bible tile opens a chooser for the three languages.
- **Print cards:** lists each language as its own game.
- **Standalone build:** builds one file per language.
- **Romanian on cards:** card PDFs switch to an embedded Unicode font, so ș, ț, ă, â and î print
  correctly.

---

## Problem Frame

The user runs Bible bingo for audiences who speak Romanian, English or Spanish. The 119 people and
pictures are the same in every language; only the names change (Moses / Moise / Moisés). Each
language needs its own game, its own printed cards and its own portable HTML file.

Three things in the current code stand in the way:

- **One mode per game.** Each `Mode` in `bingo/modes.py` is exactly one game with one catalogue,
  and its id is used everywhere: the URL, the history folder, the browser storage key, the CSS
  class and the build file name. There is no notion of one game in several languages.
- **One name column.** `load_catalogue` in `bingo/catalogue.py` reads a fixed `name` column.
- **Latin-1 only PDFs.** The card PDF uses the built-in Helvetica font, which only covers
  Latin-1 (`_latin1` in `bingo/card_pdf.py`). Spanish fits in Latin-1, but the Romanian letters
  ș ț ă (and their capitals) would print as "?".

---

## Requirements

- R1. Bible bingo can be played in English, Romanian and Spanish. Each language keeps its own
  progress: draws, run numbers, history files, and the browser game in standalone files.
- R2. Every person has a name in each language. The picture is the same in every language.
- R3. Only names are translated. Buttons, status text, the reset dialog and the home page stay in
  English. Page and PDF titles say which language it is, e.g. "Bible Bingo · Română".
- R4. Clicking the Bible tile on the home page asks which language to play. A language that can't
  be played is shown as unavailable, with the reason.
- R5. Print cards offers all three Bible languages, and each one's cards show names in that
  language. Romanian letters print correctly.
- R6. The standalone build can make a Bible file for any of the three languages.
- R7. The current Bible game and its history carry on as the English game. Old links to
  `/play/bible` still work.
- R8. Claude drafts the Romanian and Spanish names using the usual Bible forms (Romanian:
  Cornilescu; Spanish: Reina-Valera 1960). The user reviews them before the work ships.
- R9. Satan stays out in every language, and names stay unique within each language.

---

## Key Technical Decisions

- **One mode per language, grouped into a "family".** Add `bible-en`, `bible-ro` and `bible-es`
  to the registry. `Mode` gains three fields:
  - `family`: the shared tile, logo and colours. It is `"bible"` for all three and defaults to
    the id for the other games.
  - `language`: the label shown to people, e.g. `"Română"`. It is `None` for the other games.
  - `name_column`: the CSV column the names come from.

  Most of the app already works per mode: game stores, routes, the PDF and the build. So each
  language gets separate progress (R1) without new game logic. *Rejected:* a single `bible` mode
  with a language parameter. That would have to change the history, storage, routes and build
  code to carry a second key everywhere.
- **One CSV with a column per language.** `images/bible/bible.csv` becomes
  `name,name_ro,name_es,image`. English stays in `name`, so the existing format, the
  `name,image` rule for Pokémon and the README examples keep working. One row per person means a
  language can never point at a different picture (R2). `load_catalogue` takes a `name_column`
  argument, defaulting to `name`. A missing column or an empty cell makes only that language
  unavailable (the usual "Unavailable: …" handling), because Bible modes are not `required`.
- **Keep the English game's identity where it is stored.**
  - History moves from `history/bible/` to `history/bible/en/`, using the same approach as the
    old Pokémon history move. Romanian and Spanish go in `history/bible/ro/` and
    `history/bible/es/`.
  - `Mode` gains a `history_path` field, defaulting to the id, so the folder isn't derived from
    the id. Bible languages use `bible/en`, `bible/ro` and `bible/es`.
  - The English standalone storage key stays `bingo:bible:v1`, so a game saved in an existing
    standalone file carries on in the new English file. Romanian and Spanish use
    `bingo:bible-ro:v1` and `bingo:bible-es:v1`.
  - `/play/bible` redirects to `/play/bible-en` (R7).
  - Old ids resolve through one alias table, `MODE_ALIASES = {"bible": "bible-en"}`. The routes
    (`/play`, `/api/…`, `/cards.pdf`) and the build script all use the same lookup.
    `get_mode` alone is not enough, because the routes look modes up in dicts directly.
  - The English standalone file keeps its name, `dist/bingo_bible.html`. A browser may scope
    `file://` storage per file, so the saved game only carries on reliably if the name doesn't
    change.
- **Styling follows the family, not the id.** The game page's `<body>` and logo classes use
  `mode-<family>` and `stage-placeholder-<family>`. All three languages get the purple page and
  book logo without copying CSS.
- **Home page groups modes by family.** The route hands the template one tile per family:
  - **Pokémon and Classic:** stay plain links.
  - **Bible:** the tile stays a link that also opens a Bootstrap modal with three language
    buttons. The home page doesn't load Bootstrap's JS yet; it will. Without JS, the tile's link
    falls back to `/play/bible-en`.
  - **Print cards:** lists each mode as before. The labels show the language, e.g.
    "Bible · Română".
- **Embed a Unicode font in card PDFs.** Bundle DejaVu Sans (regular and bold) under
  `bingo/fonts/` with its licence. Register it in `bingo/card_pdf.py` for every mode and drop
  `_latin1`. fpdf2 embeds only the letters actually used, so PDFs stay small; the repo grows by
  about 1.4 MB of font files. *Rejected:* replacing ș and ț with s and t. That misspells names
  for a Romanian audience.
- **Titles have one format.** A language mode's game title is "Bible Bingo · Română". It is used
  for the page `<h1>` and `<title>`, the PDF title and the card heading. Other games keep
  "Pokémon Bingo" / "Classic Bingo". The shorter "Bible · Română" is only the Print cards option
  label.
- **Translations are data that the user reviews.** Claude fills `name_ro` and `name_es` with the
  usual Bible forms. Rules:
  - Qualifiers are translated too: "Iosif (fiul lui Iacov)", "José (hijo de Jacob)".
  - Romanian uses ș and ț with a comma below (U+0219/U+021B), not the cedilla forms.

  Implementation stops for the user's review of the CSV before shipping (R8).

---

## High-Level Technical Design

How one Bible family becomes three games:

```mermaid
flowchart LR
  CSV["images/bible/bible.csv<br/>name · name_ro · name_es · image"]
  CSV -->|name| EN["mode bible-en<br/>history/bible/en<br/>bingo:bible:v1"]
  CSV -->|name_ro| RO["mode bible-ro<br/>history/bible/ro<br/>bingo:bible-ro:v1"]
  CSV -->|name_es| ES["mode bible-es<br/>history/bible/es<br/>bingo:bible-es:v1"]
  EN & RO & ES --> TILE["Home: one Bible tile → language chooser"]
  EN & RO & ES --> PDF["Print cards: three options, Unicode font"]
  EN & RO & ES --> BUILD["build_standalone --mode bible-xx"]
```

What happens when someone picks a game on the home page:

```mermaid
flowchart TD
  T[Click a home tile] --> F{Family has<br/>several languages?}
  F -- no --> P["/play/&lt;id&gt;"]
  F -- yes --> M[Language chooser modal]
  M --> A{Language available?}
  A -- yes --> P
  A -- no --> D[Disabled button with the reason]
```

---

## Implementation Units

### U1. Languages in the mode registry and catalogue loader

**Goal:** Bible becomes three modes that read their names from different columns of one CSV, and
each language that can't be played fails on its own.

**Requirements:** R1, R2, R9

**Dependencies:** none

**Files:**
- Modify: `bingo/modes.py`, `bingo/catalogue.py`
- Modify: `images/bible/bible.csv` (add `name_ro` and `name_es` headers; filling them in is U5)
- Test: `tests/test_modes.py`, `tests/test_catalogue.py`

**Approach:**
- `load_catalogue(csv_path, name_column="name")`:
  - The header must include `name_column` and `image`.
  - An empty cell in `name_column` is an error naming the line and column.
  - Duplicate checks apply within the chosen column.
  - Other columns are ignored, as now.
- `Mode` gains `family` (default: the id), `language` (default `None`), `name_column`
  (default `"name"`) and `history_path` (default: the id).
- `Mode` also gains two display helpers:
  - `game_title`: "Bible Bingo · Română" for a language, otherwise "<title> Bingo".
  - `option_label`: "Bible · Română" for a language, otherwise the plain title.
- `MODES` keeps the order Pokémon, Bible (en, ro, es), Classic.
- `load_mode_catalogue` passes `mode.name_column`.
- Add `MODE_ALIASES = {"bible": "bible-en"}` and a `resolve_mode_id` helper. `get_mode` uses
  it. U2 wires it into the routes, and U6 wires it into the build script, where argparse
  `choices` must include the aliases.

**Patterns to follow:**
- The existing `Mode` dataclass defaults.
- How `mode_status` turns a broken optional catalogue into "unavailable".

**Test scenarios:**
- Happy path: a temp CSV with `name,name_ro,image` loads English names via `name` and Romanian
  names via `name_ro`, and both point at the same image paths.
- Error path: a missing `name_es` column → the Spanish mode is unavailable with a reason naming
  the column, while English and Romanian load.
- Error path: one blank `name_ro` cell → Romanian is unavailable with the line number; the others
  are fine.
- Error path: a duplicate name within `name_ro` → Romanian is unavailable. The same name
  appearing in two different columns is fine.
- Edge: Pokémon's `name,image` CSV still loads with no changes.
- Edge: `get_mode("bible")` returns the English mode, and an unknown id still raises
  `UnknownModeError`.
- `game_title` is "Bible Bingo · Română" and `option_label` is "Bible · Română" for Romanian. For
  Pokémon they are "Pokémon Bingo" and "Pokémon".
- `resolve_mode_id("bible")` is `"bible-en"`, and real ids pass through unchanged.

**Verification:** with the `name_ro` and `name_es` headers present and their cells empty, the app
starts. English Bible
plays, and Romanian and Spanish show as unavailable with a clear reason.

---

### U2. Separate history per language and moving the English history

**Goal:** each language gets its own history folder, and the existing Bible runs carry on as
English.

**Requirements:** R1, R7

**Dependencies:** U1

**Files:**
- Modify: `bingo/__init__.py`, `bingo/game.py`, `bingo/routes.py`
- Test: `tests/test_game.py`, `tests/test_routes.py`, `tests/test_bible_end_to_end.py`

**Approach:**
- Game stores are created at `history_dir / mode.history_path` and keyed by mode id.
- Generalise `migrate_pokemon_history` into a helper that moves run files from one folder into a
  subfolder: `history/` → `history/pokemon/` and `history/bible/` → `history/bible/en/`. Keep the
  current guarantees: never overwrite, leave other files alone, and a second run finishes a
  partial move.
- `/play/bible` redirects (308) to `/play/bible-en`.
- `_game` and `cards_pdf` resolve ids through `resolve_mode_id`. So `/api/bible/draw` from an
  English page left open during the upgrade still works, and so does `/cards.pdf?mode=bible`.
- Tests that need Romanian names use a temporary CSV with `name_ro` filled in (the existing
  `bible_csv` helpers in `tests/test_routes.py` and `tests/test_modes.py`). They don't wait for
  the real translations from U5.

**Patterns to follow:** `migrate_pokemon_history` in `bingo/game.py` and its tests.

**Test scenarios:**
- Covers R7: run files in `history/bible/` are moved to `history/bible/en/` on startup, and the
  English game resumes at the same run and draw count.
- Edge: a file with the same name already in `bible/en/` is left alone, not overwritten.
- Edge: a second startup moves nothing more.
- Integration: one draw in `bible-ro` writes only to `history/bible/ro/run_001_*.csv`, with a
  `person` column header holding the Romanian name. The English and Spanish folders don't
  change.
- A bad Romanian history file disables only Romanian. English and Spanish still play.
- `GET /play/bible` redirects to `/play/bible-en`.
- `POST /api/bible/draw` draws in the English game, and `/cards.pdf?mode=bible&count=2` returns
  English cards.

**Verification:** after starting the app on a copy of the real `history/`, the English Bible game
shows the same draws as before. Drawing in each language fills only its own folder.

---

### U3. Home page language chooser, print options and game page labels

**Goal:** the user picks a Bible language from the home tile, prints cards for any language, and
the game page says which language is playing.

**Requirements:** R3, R4, R5

**Dependencies:** U1

**Files:**
- Modify: `bingo/routes.py`, `templates/home.html`, `templates/game.html`
- Modify: `bingo/card_pdf.py` (title text only; the font is U4)
- Test: `tests/test_routes.py`, `tests/test_bible_end_to_end.py`

**Approach:**
- `index()` groups the mode statuses into families, in registry order, and passes them to the
  template.
- **Single-language families:** render exactly as today.
- **The Bible family:**
  - The tile is an `<a>` with `data-bs-toggle="modal"` pointing at a language modal. Its `href`
    is the first playable language, used when JS is off.
  - The tile keeps the `.mode-tile` hover and focus styles. Its logo and `data-mode` use the
    family (`mode-tile-mark-bible`, `data-mode="bible"`), not the id.
  - The tile's second line says it opens a chooser: "119 to draw · English, Română, Español".
  - The tile is disabled only if no language can be played.
  - **The modal:** mirror the reset modal in `templates/game.html`. It has an
    `aria-labelledby` title "Choose a language" and a close button. The buttons are in a fixed
    order, English, Română, Español, each labelled with its own language name. An available
    language is a link. An unavailable one is a disabled button with its reason as visible text
    underneath ("Unavailable: …" or "Coming soon"). Use Bootstrap's own focus trap and
    return-focus.
- `home.html` loads the vendored Bootstrap bundle.
- **Print cards select:** one option per mode, labelled `option_label`, so there are three Bible
  options. Keep the existing `disabled` and "(not available)" handling. The first option is still
  the default. The download name uses the mode id: `bible-ro-bingo-cards-10.pdf`.
- **Game page:**
  - Heading and `<title>`: `game_title` ("Bible Bingo · Română"). Check it at phone width.
  - The body and logo classes use `family`, so the existing `.mode-bible` and
    `.stage-placeholder-bible` CSS applies to all three.
- **PDF:** the title and card heading use `game_title`. They don't add "Bingo" a second time.

**Patterns to follow:**
- The current `mode-tile` markup and the disabled-tile branch in `templates/home.html`.
- The reset modal in `templates/game.html` for the Bootstrap modal markup.

**Test scenarios:**
- Happy path: the home page has one Bible tile and a modal (with `aria-labelledby` and a
  "Choose a language" title) with links to `/play/bible-en`, `/play/bible-ro` and
  `/play/bible-es`, in that order. There are no separate tiles per language.
- Edge: English unavailable but Romanian available → the tile's `href` is `/play/bible-ro`.
- Happy path: the Print cards select has options `bible-en`, `bible-ro` and `bible-es`, labelled
  with their languages.
- Edge: Spanish unavailable (a temp CSV without `name_es`) → its modal entry is disabled and
  shows the reason, and English and Romanian are still links.
- Edge: every Bible language unavailable → the tile itself is disabled, as today.
- Happy path (temporary CSV with Romanian names): `/play/bible-ro` shows "Bible Bingo · Română",
  has `<body class="mode-bible">`, and its embedded catalogue uses Romanian names with the same
  image URLs as English.
- Pokémon and Classic pages and tiles are unchanged (the existing tests still pass).
- `/cards.pdf?mode=bible-es&count=2` returns a 2-page PDF named `bible-es-bingo-cards-2.pdf`.

**Verification:** in the browser, clicking Bible opens the chooser, and each language opens its
own game, purple with the book logo, showing translated names. Print cards downloads a PDF for
each language.

---

### U4. Unicode font for card PDFs

**Goal:** Romanian (and any other non-Latin-1) letters print correctly on cards.

**Requirements:** R5

**Dependencies:** none (can run in parallel with U1–U3)

**Files:**
- Create: `bingo/fonts/DejaVuSans.ttf`, `bingo/fonts/DejaVuSans-Bold.ttf`,
  `bingo/fonts/LICENSE-DejaVu.txt`
- Modify: `bingo/card_pdf.py`, `requirements-dev.txt` (add `pypdf`)
- Test: `tests/test_card_pdf.py`

**Approach:**
- Register DejaVu Sans regular and bold with fpdf2's `add_font` and use it wherever Helvetica is
  used now. Remove `_latin1`.
- Keep the existing "shrink, then shorten to fit the cell" logic. It measures with the active
  font, so it adapts without changes. Re-check that long names still fit, because DejaVu is a
  little wider than Helvetica.
- Get the fonts from the official DejaVu release, version 2.37. They are free to redistribute
  under the Bitstream Vera licence with DejaVu changes. Keep that licence file next to the fonts.
- `build_standalone` doesn't touch PDFs, so the HTML files stay the same size.
- **Existing PDF tests will break.** With an embedded TTF font, fpdf2 writes text as glyph IDs,
  so the tests that search raw PDF bytes fail: `(FREE)`, `(Mew)`, the card ids and the
  `Supercalifrag…` trim regex. Add `pypdf` as a dev dependency and a test helper that extracts
  each page's text (pypdf reads fpdf2's ToUnicode map). Rewrite those assertions to use it.

**Test scenarios:**
- Happy path: a card PDF with "Ștefan", "Țara" and "Avraam" in its catalogue gives back exactly
  those names when the text is extracted with pypdf.
- The existing card tests (FREE square, column letters, card ids, page count, long-name
  shortening) pass again using the extraction helper.
- Edge: Pokémon names with é ("Flabébé" style) still print.
- Edge: the longest Romanian and Spanish names fit their cells (extend the existing long-name
  test).
- Provide a small helper that reports whether the bundled font covers a string (from its
  fontTools character map; fpdf2 already depends on fontTools). U5 uses it for every name in
  every language.

**Verification:** printing Romanian cards and opening the PDF shows correct diacritics. The file
size stays in the same range as today (tens of KB per card).

---

### U5. Draft Romanian and Spanish names, then the user reviews them

**Goal:** fill in `name_ro` and `name_es` for all 119 people.

**Requirements:** R2, R8, R9

**Dependencies:** U1 (the columns exist), U4 (the font check)

**Files:**
- Modify: `images/bible/bible.csv`
- Test: `tests/test_bible_catalogue.py`

**Approach:**
- **Romanian:** usual Cornilescu forms (Moise, Avraam, Iacov, Ilie, Elisei, Ioan Botezătorul,
  Petru, Pavel). **Spanish:** usual Reina-Valera 1960 forms (Moisés, Abraham, Jacob, Elías,
  Eliseo, Juan el Bautista, Pedro, Pablo).
- Translate the qualifiers and group names too:
  - Romanian: "Iosif (fiul lui Iacov)", "Iacov (fiul lui Zebedei)", "Cei trei magi",
    "Priscila și Acuila", "Regele Saul", "Soția lui Lot".
  - Spanish: "José (hijo de Jacob)", "Santiago (hijo de Zebedeo)", "Los tres sabios",
    "Priscila y Aquila", "El rey Saúl", "La mujer de Lot".
- Use comma-below ș and ț. A test rejects the cedilla forms ş and ţ.
- **Review gate:** after drafting, show the user a three-column table (English / Română /
  Español) and wait for corrections before moving on to U6. Names where usage varies (e.g.
  Spanish "Santiago" vs "Jacobo") are flagged in the table rather than chosen silently.

**Test scenarios:**
- Each language has 119 non-empty, unique names.
- No name in any language matches satan, lucifer, satana or satanás (case-insensitive).
- Romanian names contain no cedilla ş or ţ.
- Every name in every language is covered by the bundled font (the helper from U4). This
  replaces the Latin-1 check in `tests/test_bible_catalogue.py`.
- Spot checks: Moses → "Moise" / "Moisés"; John the Baptist → "Ioan Botezătorul" /
  "Juan el Bautista"; Joseph (son of Jacob) → "Iosif (fiul lui Iacov)" / "José (hijo de Jacob)".

**Verification:** the user has approved the names, and the catalogue tests pass for all three
languages.

---

### U6. Standalone builds per language, docs and end-to-end checks

**Goal:** a portable file for each language, documentation and a full pass over every surface.

**Requirements:** R6, R7

**Dependencies:** U1–U5

**Files:**
- Modify: `scripts/build_standalone.py`, `README.md`, `docs/maintenance-notes.md`
- Test: `tests/test_build_standalone.py`, `tests/test_bible_end_to_end.py`

**Approach:**
- `--mode` accepts `bible-en`, `bible-ro` and `bible-es`. `--mode bible` still works as English,
  through the alias from U1.
- Default output: `dist/bingo_bible.html` (English keeps its old name), `dist/bingo_bible-ro.html`
  and `dist/bingo_bible-es.html`.
- argparse `choices` include the aliases, and `build()` resolves the id before choosing the
  output name.
- In its `--csv` branch, `load_for_build` passes `name_column=mode.name_column`. Otherwise a
  Romanian build from a custom CSV would show English names.
- Help text lists the languages, and the page title says the language.
- **README:**
  - Bible line: "in English, Romanian or Spanish".
  - How to pick a language.
  - The build commands.
  - The `history/bible/<lang>/` layout.
  - The new CSV columns under "Changing the Bible people".
- **Maintenance notes:**
  - How to add a fourth language: a column, a `Mode` entry, a storage key and a history folder.
  - Why English keeps `bingo:bible:v1`.
  - The bundled font and its licence.
  - That translations are reviewed data.
  - **Renaming rule:** finish (reset) a language's current game before changing a name in that
    language's column. History files and saved browser games refer to people by the name shown,
    so renaming someone already drawn makes that language "Unavailable" until it is reset.
- Parametrise the end-to-end Bible tests over the three languages.

**Test scenarios:**
- For each language, the build has 119 embedded PNGs, the translated names (e.g. "Moise" in the
  Romanian file) and the right storage key.
- The English file keeps `bingo:bible:v1`, and Romanian uses `bingo:bible-ro:v1`.
- `--mode bible` builds the English file to `dist/bingo_bible.html`.
- `--mode bible-ro --csv <temp csv>` embeds the Romanian names from that CSV.
- End to end, per language: the page loads, one draw is saved under `history/bible/<lang>/`, and
  3 cards print.

**Verification:** each language's file plays offline from `file://` in a browser and shows
translated names. Browser check (agent-browser, temporary history folder):
- the home chooser;
- one draw per language;
- each language's PDF opens with correct diacritics.

---

## Scope Boundaries

- Only Bible names are translated. The UI text, home page, Pokémon and Classic stay English.
- Three languages only. Adding more is documented but not built.
- No switching language mid-game. Each language is its own game.
- The pictures don't change.

### Deferred to Follow-Up Work

- A UI language switch (translated buttons and headings), if it's wanted later.

---

## System-Wide Impact

- **Mode ids change for Bible.** URLs, the API, the PDF `mode=` value and the build `--mode` move
  from `bible` to `bible-en`, `bible-ro` and `bible-es`. The shared `MODE_ALIASES` lookup and the
  `/play/bible` redirect keep old links, open pages, print links and build commands working.
- **History layout.** `history/bible/` becomes a parent folder. The one-time move must run before
  the English store is created, or it would start a new run 001 next to the old files.
- **The PDF font changes for every game.** Pokémon and Classic cards will look slightly
  different (DejaVu instead of Helvetica). Re-check their long-name fitting too.
- **Tests that hard-code `bible`** (route, end-to-end, build, catalogue) all need updating.

---

## Risks & Dependencies

- **Translation accuracy.** Names drafted by Claude can be wrong or use a less common form.
  Mitigation: the review gate in U5, with uncertain names flagged.
- **The history move runs on real data.** Mitigation: it reuses the move-without-overwrite helper
  that's already tested. Verify in the browser against a copy of `history/`, never the real
  folder.
- **Getting the font files** needs a network download during implementation. If that's not
  possible, stop and ask the user to provide the files rather than switching to a different font.
- **Editing a translation after games were played** disables that language until its current game
  is reset (see the renaming rule in U6).
- **Running older code after the history move** finds no run files in `history/bible/` and starts
  a new run 001. Don't switch back to an older version after upgrading.
- **Bootstrap JS on the home page** adds about 80 KB to the home page; it's local and offline,
  so this is acceptable.

---

## Sources

- `bingo/modes.py`, `bingo/catalogue.py`, `bingo/game.py` (`migrate_pokemon_history`),
  `bingo/card_pdf.py` (`_latin1`), `bingo/routes.py`, `templates/home.html`,
  `scripts/build_standalone.py`
- `docs/maintenance-notes.md`
