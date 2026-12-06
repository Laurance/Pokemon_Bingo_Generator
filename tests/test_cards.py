import random

import pytest

from bingo.cards import (
    MAX_CARDS,
    CardRequestError,
    card_id,
    generate_cards,
    validate_count,
)
from bingo.catalogue import Catalogue, Item
from bingo.modes import classic_catalogue, get_mode

CLASSIC = get_mode("classic")
POKEMON = get_mode("pokemon")
RANGES = {"B": (1, 15), "I": (16, 30), "N": (31, 45), "G": (46, 60), "O": (61, 75)}


def picture_catalogue(n):
    return Catalogue(Item(name=f"P{i}") for i in range(n))


def columns(card):
    return [[row[c] for row in card.rows] for c in range(5)]


def test_classic_cards_follow_the_american_columns():
    # AE2
    for card in generate_cards(CLASSIC, classic_catalogue(), 50, random.Random(1)):
        assert card.rows[2][2] is None
        names = [cell.name for row in card.rows for cell in row if cell]
        assert len(names) == 24 == len(set(names))
        for letter, column in zip("BINGO", columns(card)):
            numbers = [int(cell.name.split()[1]) for cell in column if cell]
            low, high = RANGES[letter]
            assert all(low <= n <= high for n in numbers)
            assert all(cell.column == letter for cell in column if cell)
            assert len(numbers) == (4 if letter == "N" else 5)


def test_classic_columns_read_low_to_high():
    card = generate_cards(CLASSIC, classic_catalogue(), 1, random.Random(2))[0]
    for column in columns(card):
        numbers = [int(cell.name.split()[1]) for cell in column if cell]
        assert numbers == sorted(numbers)


def test_24_entry_catalogue_puts_every_entry_on_every_card():
    catalogue = picture_catalogue(24)
    for card in generate_cards(POKEMON, catalogue, 10, random.Random(3)):
        assert card.rows[2][2] is None
        assert sorted(c.name for row in card.rows for c in row if c) == sorted(catalogue.names)


def test_larger_catalogue_picks_24_distinct_entries():
    catalogue = picture_catalogue(30)
    for card in generate_cards(POKEMON, catalogue, 10, random.Random(4)):
        names = [c.name for row in card.rows for c in row if c]
        assert len(names) == 24 == len(set(names))
        assert set(names) <= set(catalogue.names)


@pytest.mark.parametrize("mode, catalogue", [(CLASSIC, classic_catalogue()),
                                             (POKEMON, picture_catalogue(24))])
def test_cards_are_numbered_and_all_different(mode, catalogue):
    # AE3
    cards = generate_cards(mode, catalogue, 30, random.Random(5))
    assert [c.number for c in cards] == list(range(1, 31))
    assert len({c.signature for c in cards}) == 30


def test_too_small_catalogue_is_refused():
    with pytest.raises(CardRequestError, match="at least 24 entries.*has 23"):
        generate_cards(POKEMON, picture_catalogue(23), 1)


class StuckRandom(random.Random):
    """Always deals the same card."""

    def sample(self, population, k):
        return list(population)[:k]


def test_impossible_uniqueness_gives_up_instead_of_looping():
    with pytest.raises(CardRequestError, match="Couldn't make 2 different"):
        generate_cards(POKEMON, picture_catalogue(24), 2, StuckRandom())


@pytest.mark.parametrize("raw", ["", " ", "abc", "0", "-3", "2.5", "501", "²", "+5", None])
def test_invalid_counts_are_refused(raw):
    # AE4
    with pytest.raises(CardRequestError, match="between 1 and 500"):
        validate_count(raw)


@pytest.mark.parametrize("raw, count", [("1", 1), (" 30 ", 30), ("500", 500), (7, 7)])
def test_valid_counts(raw, count):
    assert validate_count(raw) == count


def test_max_cards_is_500():
    assert MAX_CARDS == 500


@pytest.mark.parametrize("number, count, expected",
                         [(1, 3, "1"), (7, 30, "07"), (30, 30, "30"), (7, 500, "007")])
def test_card_ids_are_padded_to_the_batch_width(number, count, expected):
    assert card_id(number, count) == expected
