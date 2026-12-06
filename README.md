# Bingo

A local web page for calling bingo games. Pick a game on the home page:

- **Pokémon**: press **Generate** to shuffle through the artwork for about three seconds and
  land on a random Pokémon that hasn't been drawn yet.
- **Classic**: American 75-ball bingo. B 1–15, I 16–30, N 31–45, G 46–60, O 61–75, called as
  "B 12" and so on.
- **Bible**: the same as Pokémon, with 100 people from the Bible, in **English, Romanian or
  Spanish**. Clicking the Bible tile asks which language to play. Each language is a separate
  game with its own progress. Only the names change; the pictures and buttons stay the same
  (see [Changing the Bible people](#changing-the-bible-people)).

Everything drawn appears in the panel on the right, and each game is saved to its own CSV file.
The home page can also print random cards for any game as one PDF.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # or requirements.txt if you don't need the tests
```

The Pokémon artwork in `images/pokemon/` is already downloaded. To fetch it again (needs
internet), delete the images you want replaced and run:

```bash
python scripts/download_artwork.py
```

The script keeps any image that already exists, so your own replacements are never overwritten.

## Running

```bash
python app.py
```

Open <http://127.0.0.1:5000> and pick a game. The app only listens on this computer and works
offline.

- **Generate** draws one item. It's disabled during the shuffle and once everything is drawn.
- **Reset game** asks for confirmation, then starts a new game. The old game's file is kept.
  It's disabled until something has been drawn, so an empty game is never thrown away.
- Each game keeps its own progress. Switching from Pokémon to Classic and back carries on where
  each one left off, and so does refreshing the page or restarting the app.
- **← All games** goes back to the home page.

## Printing cards

On the home page, under **Print cards**, choose the game and how many cards (1 to 500), then
press **Generate PDF**. You get one PDF with one random card per A4 page:

- Every card is a 5×5 grid with a FREE square in the middle.
- Classic cards have B-I-N-G-O columns, with each column's numbers from its own range.
- Bible has three entries, **Bible · English**, **Bible · Română** and **Bible · Español**. Each
  one's cards show the names in that language.
- Pokémon cards show 24 Pokémon with their pictures and names. With 24 Pokémon in the list,
  every card has all of them in a different order, so play for lines, not a full card.
- Each page shows the game and a card number (Card 01, Card 02…). Numbers restart in every
  PDF. No two cards in the same PDF are the same.

Cards aren't saved anywhere. Each PDF is made fresh.

## Play on another computer (no Python needed)

Build a single file that holds one game and everything it needs:

```bash
python scripts/build_standalone.py --mode pokemon    # writes dist/bingo_pokemon.html (about 5 MB)
python scripts/build_standalone.py --mode classic    # writes dist/bingo_classic.html (well under 1 MB)
python scripts/build_standalone.py --mode bible-en   # writes dist/bingo_bible.html (under 1 MB)
python scripts/build_standalone.py --mode bible-ro   # writes dist/bingo_bible-ro.html
python scripts/build_standalone.py --mode bible-es   # writes dist/bingo_bible-es.html
```

Send just that one file by email, chat or USB stick. On the other computer, **double-click
it** and it opens in the web browser (Edge or Chrome on Windows). There's nothing to install and
no internet needed. The file has only that game's page, with no home page and no card printing.

How it differs from `python app.py`:

- The game is remembered **in that browser**, so refreshing or closing and reopening the file
  carries on where it left off. Opening it in a different browser, or clearing the
  browser's history and site data, starts a new game.
- There are no CSV files on disk. Press **Download history** to save the current game as a CSV
  in the same format as below.
- To change the Pokémon or pictures, edit `images/pokemon/pokemon.csv` and the pictures here, rebuild,
  and send the new file. If the list changed, the old game on the other computer starts fresh.

The Pokémon file used to be called `bingo.html`. `bingo_pokemon.html` uses the same saved-game
slot, so a game already in progress in that browser should carry on. Replace the old file with
the new one. To be safe, draw once in the new file and check that the earlier draws are still
listed.

Each Bible language is its own file and its own saved game. `--mode bible` still works and
builds English. The English file keeps its old name and saved-game slot, so a game in progress
carries on.

The build checks the catalogue the same way the app does and refuses to build if anything is
wrong. Building Bible without `images/bible/bible.csv` stops with a message.

## Game history

Each game is written to `history/<game>/run_NNN_YYYY-MM-DD_HH-MM-SS.csv`, where `<game>` is
`pokemon`, `classic`, `bible/en`, `bible/ro` or `bible/es`. That's the run number, then the time the game started. A row is
added as soon as something is drawn:

```csv
draw,pokemon,drawn_at
1,Pikachu,2026-10-11T19:02:13
```

Classic files use `number` as the middle column (`1,B 12,…`) and Bible files use `person`.

The game with the highest run number is the current one. Don't edit it while the app is
running. If you edit it so it no longer matches the catalogue, the app refuses to start and says
which file is wrong.

Pokémon games from before there were several games lived directly in `history/`. The app moves
them into `history/pokemon/` the first time it starts, and the current game carries on. It never
overwrites a file and leaves anything else in `history/` alone. In the same way, Bible games from
before there were languages are moved from `history/bible/` into `history/bible/en/` and carry on
as the English game.

## Changing the Pokémon

`images/pokemon/pokemon.csv` lists one Pokémon per line: the name, then the picture's file
name (relative to the CSV):

```csv
name,image
Pikachu,pikachu.png
```

To swap an image, replace the file in `images/pokemon/`. To add or remove a Pokémon, edit the
CSV and the images folder. Images must live inside `images/`. The app checks the catalogue when
it starts and names any bad row. Printing cards needs at least 24 Pokémon.

## Changing the Bible people

`images/bible/bible.csv` lists one person per line, with the name in each language and one
picture:

```csv
name,name_ro,name_es,image
Moses,Moise,Moisés,pixelart/x8/moses.png
```

`name` is English, `name_ro` Romanian and `name_es` Spanish. Each column must have a name in
every row, and no name twice. If a column has a mistake, only that language shows as unavailable
in the chooser. Write Romanian ș and ț with the comma below, not the cedilla (ş, ţ); a test checks
this.

**Before renaming someone in a language, finish that language's current game** (Reset game).
History files and saved browser games refer to people by the name shown. If you rename a person
who was already drawn in the current game, that language shows as unavailable and can't be opened
to reset it. To recover, change the name back, or move that language's newest file out of
`history/bible/<language>/`. A standalone file in that case starts a new game.

The pictures are our own pixel-art sprites, drawn by `scripts/pixelart/bible_sprites.py` from
`images/bible/pixelart/characters.csv`, which has one row per person with what makes them
unique (item, headwear, clothes, colours). To change how someone looks, edit their row and run:

```bash
python scripts/pixelart/bible_sprites.py          # every sprite, plus contact-sheet.png
python scripts/pixelart/bible_sprites.py moses    # just one
```

The game uses the 512-pixel exports in `images/bible/pixelart/x8/`. How the sprites are made is in
[docs/pixel-art-guide.md](docs/pixel-art-guide.md). Satan is deliberately left out.

Restart `python app.py` after editing the list. If the list has a mistake, such as a missing
picture, the Bible tile says what's wrong and the other games keep working. Printing Bible cards
needs at least 24 people.

## Notes for later

[docs/maintenance-notes.md](docs/maintenance-notes.md) collects the known limits, decisions and
to-dos: picture quality, the licence check before sharing the repo, game colours and logos, and
how to add a game.

## Tests

```bash
pytest --cov=bingo --cov-branch
```

The tests for the standalone game logic (`tests/js/`) run through Node's built-in test runner
when `node` is installed (no npm packages needed). Otherwise pytest skips them.
