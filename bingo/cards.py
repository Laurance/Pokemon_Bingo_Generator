"""Random 5×5 bingo cards with a FREE centre, for printing.

Pure rules, no PDF: `generate_cards` turns a mode's catalogue into card grids.
"""

import secrets
from dataclasses import dataclass

SIZE = 5
CENTRE = (2, 2)
CELLS = SIZE * SIZE - 1  # 24 items around the FREE centre
MAX_CARDS = 500
MAX_ATTEMPTS_PER_CARD = 1000


class CardRequestError(ValueError):
    """The card request can't be met; the message is meant for the person asking."""


@dataclass(frozen=True)
class Card:
    number: int  # 1-based, unique within one batch
    rows: tuple  # SIZE rows of SIZE cells; each cell is a catalogue Item, or None for FREE

    @property
    def signature(self):
        return tuple(cell.name if cell else None for row in self.rows for cell in row)


def validate_count(raw):
    """Parse the requested number of cards (1 to MAX_CARDS) or raise CardRequestError."""
    text = str(raw or "").strip()
    if not (text.isascii() and text.isdigit()) or not 1 <= int(text) <= MAX_CARDS:
        raise CardRequestError(f"Enter a whole number of cards between 1 and {MAX_CARDS}.")
    return int(text)


def card_id(number, count):
    """The number printed on a card, padded to the width of the batch: 01-30, or 1-3."""
    return str(number).zfill(len(str(count)))


def _grid(cells):
    """Lay 24 cells out row by row around the FREE centre."""
    cells = list(cells)
    cells.insert(CENTRE[0] * SIZE + CENTRE[1], None)
    return tuple(tuple(cells[r * SIZE:(r + 1) * SIZE]) for r in range(SIZE))


def _column_card_maker(mode, catalogue):
    """Cards whose columns each draw from their own group, e.g. Classic B 1-15 ... O 61-75."""
    order = {item: i for i, item in enumerate(catalogue)}  # catalogue runs low to high
    groups = [[item for item in catalogue if item.column == letter] for letter, _ in mode.columns]
    centre_column = CENTRE[1]

    def make(rng):
        columns = []
        for index, group in enumerate(groups):
            centre = index == centre_column
            picks = sorted(rng.sample(group, SIZE - 1 if centre else SIZE), key=order.get)
            if centre:
                picks.insert(CENTRE[0], None)
            columns.append(picks)
        return tuple(tuple(column[r] for column in columns) for r in range(SIZE))

    return make


def _picture_card_maker(mode, catalogue):
    """Cards with any 24 catalogue entries placed around the FREE centre."""
    if len(catalogue) < CELLS:
        raise CardRequestError(
            f"{mode.option_label} cards need at least {CELLS} entries to fill the "
            f"{SIZE}×{SIZE} grid; the catalogue has {len(catalogue)}."
        )
    items = list(catalogue)
    return lambda rng: _grid(rng.sample(items, CELLS))


def generate_cards(mode, catalogue, count, rng=None):
    """Return `count` different cards for the mode, numbered from 1."""
    rng = rng or secrets.SystemRandom()
    make = (_column_card_maker if mode.columns else _picture_card_maker)(mode, catalogue)

    cards, seen = [], set()
    for number in range(1, count + 1):
        for _ in range(MAX_ATTEMPTS_PER_CARD):
            card = Card(number, make(rng))
            if card.signature not in seen:
                break
        else:
            raise CardRequestError(f"Couldn't make {count} different {mode.option_label} cards.")
        seen.add(card.signature)
        cards.append(card)
    return cards
