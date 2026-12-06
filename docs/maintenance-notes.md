# Maintenance notes

Things to know before changing the bingo games later. Setup, running and day-to-day use are in
the [README](../README.md). The plans in `docs/plans/` explain why things were built the way
they are.

## Before you share the repo

- The Pokémon artwork in `images/pokemon/` is third-party. Check its licence before making the
  GitHub repo public. The Bible pictures are our own pixel art.

## Bible pictures

- **Our own sprites.** Each person is a 64-pixel-high pixel-art sprite drawn by
  `scripts/pixelart/bible_sprites.py` from their row in `images/bible/pixelart/characters.csv`.
  The game and the cards use the 8× exports in `images/bible/pixelart/x8/`. The method is in
  [pixel-art-guide.md](pixel-art-guide.md).
- **Change someone's picture.** Edit their row in `characters.csv` (or the item's grid in
  `scripts/pixelart/items.py`) and run `python scripts/pixelart/bible_sprites.py <slug>`. The
  script refuses to run if two people would look the same.
- **Satan is left out on purpose.** A test checks that neither "satan" nor "lucifer" is in
  `bible.csv`.
- **Decisions worth remembering:**
  - Names shared by two people get a qualifier: "Joseph (son of Jacob)" and "Joseph (husband of
    Mary)", "James (son of Zebedee)" and "James (son of Alphaeus)". Young David and King David
    are one person, "David".
  - "Philip" is the evangelist of Acts 6 and 8, and Paul is "Paul (Saul)" / "Pavel (Saul)" /
    "Pablo (Saulo)" so he is not mixed up with King Saul.
  - Group pictures stay one entry: "Three Wise Men", "Priscilla and Aquila". Balaam keeps his
    donkey, Jonah his whale and Daniel his lion.

## Bible languages

- **Each language is its own mode:** `bible-en`, `bible-ro` and `bible-es` in `bingo/modes.py`.
  They share the `bible` family, which gives them one home tile, the purple colours and the book
  logo. Each has its own name column in `bible.csv`, history folder (`history/bible/<lang>/`) and
  browser storage key.
- **The old `bible` id still works.** It means English everywhere: `/play/bible` redirects,
  `/api/bible/...` and `/cards.pdf?mode=bible` resolve, and `--mode bible` builds. See
  `MODE_ALIASES`.
- **The English game kept its saved state.** It keeps the browser storage key `bingo:bible:v1`
  and the file name `dist/bingo_bible.html`. Its old history was moved into
  `history/bible/en/`. Don't run code from before languages on that history folder: it would
  start a new game.
- **Translations are reviewed data, not generated at run time.** They follow the usual
  Cornilescu (Romanian) and Reina-Valera 1960 / NTV (Spanish) forms, with these choices made by
  the user:
  - Miriam is "Miriam" in every language. The Bibles say Maria/María, which clashes with Mary.
  - Spanish James is "Santiago", with the qualifiers "hijo de Zebedeo" and "hijo de Alfeo".
  - The Three Wise Men are "Reyes Magos" in Spanish.
  - Queen of Sheba is "Împărăteasa din Seba". (Jezebel, "Izabela", was later removed.)
- **Renaming rule:** reset a language's current game before changing or removing a name in its
  column, because history and saved games refer to people by the name shown. Otherwise that
  language becomes unavailable until the name is changed back or its newest history file is moved
  away (see the README).
- **Adding a fourth language:**
  1. Add a `name_xx` column to `bible.csv`.
  2. Add a `Mode` with `family="bible"`, its `language`, `name_column`, a new `storage_key` and
     `history_path="bible/xx"`.
  3. Add its expected values to the tests.

## Card PDF font

Cards are drawn in DejaVu Sans, embedded from `bingo/fonts/` (licence in
`bingo/fonts/LICENSE-DejaVu.txt`). Only the letters used are embedded, so PDFs stay small. The
built-in PDF fonts can't print Romanian ș and ț. A test checks that every Bible name in every
language can be drawn (`missing_characters` in `bingo/card_pdf.py`).

The card text is stored as font glyph numbers, so the tests read it back with `pypdf`, which is
in `requirements-dev.txt`.

## How the app serves files

- `/images/...` serves only pictures (`.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.svg`). The
  CSV lists are not reachable from the browser. Keep it that way if you add folders.

## Game colours and logos

All in `static/css/app.css`. The game page's `<body>` has the class `mode-<family>`, and the
faded logo shown before the first draw has the class `stage-placeholder-<family>`. The family is
the game id, except for the Bible languages, which all use `bible`.

- **Pokémon:** red. The logo is a Poké Ball with the white, black-ringed button in the middle.
- **Classic:** red. The logo is a red circle with a "B" in it.
- **Bible:** purple (`#6f42c1`, darker `#59359a`) on a pale purple page. The page and its buttons,
  badge, links and highlights are all purple. The logo is a purple book with a darker spine and a
  yellow cross. It is used both on the home page tile and as the faded logo on the game page.
- The Print cards button on the home page stays red for every game.

## Reset

**Reset game** is disabled until something has been drawn. The server
(`GameStore.reset` in `bingo/game.py`) and the standalone page (`LocalGame.reset` in
`static/js/local-game.js`) also ignore a reset of an empty game. No empty history file or saved
game is created.

## Adding another game

1. Add a `Mode` to `MODES` in `bingo/modes.py` (id, title, history column, browser storage key,
   and the CSV path or generated numbers). For a game in several languages, see "Bible
   languages" above.
2. For a picture game, add `images/<game>/<game>.csv` and its pictures.
3. Add `.mode-tile-mark-<game>` and `.stage-placeholder-<game>` styles for its logo, and a
   `body.mode-<game>` block if it shouldn't be red.
4. Build its standalone page with `python scripts/build_standalone.py --mode <game>`.

## Housekeeping

- `dist/` is ignored by git. `dist/bingo.html` there is an old copy of the Pokémon page from
  before the files were named per game (`bingo_pokemon.html`, `bingo_bible.html`,
  `bingo_bible-ro.html`, `bingo_bible-es.html`, `bingo_classic.html`) and can be deleted.
- `history/` is ignored by git. Besides the game files it holds personal files (videos, PDFs)
  that the app leaves alone.
