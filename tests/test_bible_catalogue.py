"""Checks on the real Bible list in images/bible/bible.csv."""

import re
from pathlib import Path

import pytest
from PIL import Image

from bingo.card_pdf import missing_characters
from bingo.cards import CELLS
from bingo.modes import get_mode, load_mode_catalogue

ROOT = Path(__file__).resolve().parent.parent
BIBLE_IMAGES = ROOT / "images" / "bible" / "pixelart" / "x8"


LANGUAGES = ["bible-en", "bible-ro", "bible-es"]


@pytest.fixture(scope="module")
def bible():
    return load_mode_catalogue(get_mode("bible-en"), ROOT)


@pytest.fixture(scope="module", params=LANGUAGES)
def each_language(request):
    return load_mode_catalogue(get_mode(request.param), ROOT)


def test_every_language_lists_every_person_once(each_language, bible):
    assert len(each_language) == 100
    assert len(set(each_language.names)) == 100
    assert all(name.strip() == name and name for name in each_language.names)
    # One row per person: every language uses the same picture, in the same order.
    assert [p.image for p in each_language] == [p.image for p in bible]


def test_lists_every_person_once(bible):
    assert len(bible) == 100
    assert len(set(bible.names)) == len(bible.names)
    assert len(bible) >= CELLS  # enough to fill a card


def test_every_picture_is_one_of_our_pixel_art_sprites(bible):
    # The 64-pixel-high sprites from scripts/pixelart, exported at 8x: 512 high, 512-1024 wide.
    for person in bible:
        assert person.image.parent == BIBLE_IMAGES, person.name
        with Image.open(person.image) as im:
            assert im.format == "PNG"
            rgba = im.convert("RGBA")
            assert rgba.getpixel((0, 0))[3] == 0, f"{person.name}: corner isn't transparent"
            assert rgba.height == 512 and rgba.width in (512, 768, 1024), person.name


def test_satan_is_left_out(each_language):
    pattern = re.compile(r"satan|lucifer", re.I)  # also matches Satana and Satanás
    assert not [name for name in each_language.names if pattern.search(name)]
    assert not [p for p in each_language if pattern.search(p.image.name)]


def test_each_picture_is_used_once(bible):
    images = [p.image.name for p in bible]
    assert len(set(images)) == len(images)


def test_names_print_on_pdf_cards(each_language):
    assert {name: missing_characters(name) for name in each_language.names
            if missing_characters(name)} == {}


def test_romanian_uses_comma_below_s_and_t():
    romanian = load_mode_catalogue(get_mode("bible-ro"), ROOT)
    assert not [name for name in romanian.names if re.search("[şţŞŢ]", name)]  # cedilla forms


@pytest.mark.parametrize(
    "english, romanian, spanish",
    [
        ("Moses", "Moise", "Moisés"),
        ("John the Baptist", "Ioan Botezătorul", "Juan el Bautista"),
        ("Joseph (son of Jacob)", "Iosif (fiul lui Iacov)", "José (hijo de Jacob)"),
        ("Priscilla and Aquila", "Priscila și Acuila", "Priscila y Aquila"),
    ],
)
def test_some_translations(english, romanian, spanish):
    catalogues = [load_mode_catalogue(get_mode(m), ROOT) for m in LANGUAGES]
    row = catalogues[0].names.index(english)
    assert catalogues[1].names[row] == romanian
    assert catalogues[2].names[row] == spanish


def test_people_who_share_a_name_are_told_apart(bible):
    for name in [
        "Joseph (son of Jacob)",
        "Joseph (husband of Mary)",
        "James (son of Zebedee)",
        "James (son of Alphaeus)",
        "King Saul",
        "Paul (Saul)",
        "Philip",
        "David",
        "Three Wise Men",
        "Priscilla and Aquila",
    ]:
        assert name in bible, name
    for name in ["Joseph", "James", "David (Young)", "King David", "Barnabas (wise men)", "Annas"]:
        assert name not in bible, name
