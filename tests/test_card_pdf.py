import random
import re
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image
from pypdf import PdfReader

from bingo import create_app
from bingo.card_pdf import missing_characters, render_pdf
from bingo.cards import generate_cards
from bingo.catalogue import Catalogue, Item
from bingo.modes import classic_catalogue, get_mode, load_mode_catalogue

ROOT = Path(__file__).resolve().parent.parent
CLASSIC = get_mode("classic")
POKEMON = get_mode("pokemon")


def page_count(pdf):
    return len(re.findall(rb"/Type /Page\b", pdf))


def page_texts(pdf):
    """Each page's text. The font is embedded, so the raw PDF holds glyph numbers rather than
    readable letters; pypdf turns them back into text, one line per row of the card."""
    return [page.extract_text() for page in PdfReader(BytesIO(pdf)).pages]


def all_text(pdf):
    return "\n".join(page_texts(pdf))


def test_classic_pdf_has_one_page_per_card_with_ids():
    # AE3
    cards = generate_cards(CLASSIC, classic_catalogue(), 3, random.Random(1))
    pdf = render_pdf(CLASSIC, cards)
    assert pdf.startswith(b"%PDF")
    assert page_count(pdf) == 3
    for n, text in enumerate(page_texts(pdf), start=1):
        assert text.startswith("Classic Bingo\nB I N G O\n")
        assert text.endswith(f"Classic · Card {n}")
        assert " FREE " in text


def test_ids_are_padded_to_the_batch_width():
    cards = generate_cards(CLASSIC, classic_catalogue(), 12, random.Random(2))
    text = all_text(render_pdf(CLASSIC, cards))
    assert "Classic · Card 01" in text and "Classic · Card 12" in text


def png(path, colour):
    Image.new("RGBA", (40, 30), colour).save(path)


def test_picture_cards_render_real_pngs_with_names(tmp_path):
    items = []
    for i in range(24):
        path = tmp_path / f"p{i}.png"
        png(path, (i * 10, 100, 200, 255 if i % 2 else 128))  # some with transparency
        items.append(Item(name=f"Pokémon {i}", image=path))
    cards = generate_cards(POKEMON, Catalogue(items), 2, random.Random(3))
    pdf = render_pdf(POKEMON, cards)
    assert page_count(pdf) == 2
    text = all_text(pdf)
    assert re.search(r"Pokémon \d+", text)
    assert "Pokémon · Card 2" in text


def test_unreadable_picture_prints_the_name_instead(tmp_path):
    items = [Item(name=f"P{i}", image=tmp_path / "missing.png") for i in range(24)]
    cards = generate_cards(POKEMON, Catalogue(items), 1, random.Random(4))
    pdf = render_pdf(POKEMON, cards)
    assert page_count(pdf) == 1
    assert re.search(r"\bP0\b", all_text(pdf))


def test_long_names_shrink_then_shorten_to_fit_the_cell():
    long_name = "Supercalifragilistic Expialidocious Pokémon"
    items = [Item(name="Mew")] + [Item(name=f"{long_name} {i}") for i in range(23)]
    cards = generate_cards(POKEMON, Catalogue(items), 1, random.Random(5))
    pdf = render_pdf(POKEMON, cards)
    assert page_count(pdf) == 1
    text = all_text(pdf)
    assert re.search(r"\bMew\b", text)  # short names print in full
    assert long_name not in text  # too wide even at the smallest size
    assert re.search(r"Supercalifragilistic \w+\.", text)  # trimmed, ending in "."


def test_romanian_and_spanish_letters_print():
    names = ["Ștefan", "Țara", "Avraam", "Ilie Tișbitul", "Moisés", "Ñandú"]
    items = [Item(name=n) for n in names] + [Item(name=f"Nume {i}") for i in range(18)]
    text = all_text(render_pdf(get_mode("bible-ro"), generate_cards(POKEMON, Catalogue(items), 1)))
    assert all(name in text for name in names)
    assert text.startswith("Bible Bingo · Română") and text.endswith("Bible · Română · Card 1")


def test_every_title_and_footer_label_can_be_drawn():
    from bingo.modes import MODES

    for mode in MODES.values():
        assert missing_characters(mode.game_title, "B") == [], mode.id  # card heading, bold
        assert missing_characters(mode.option_label, "") == [], mode.id  # footer, regular


def test_missing_characters_reports_what_the_font_cannot_draw():
    assert missing_characters("Ștefan Țara ăâî Moisés") == []
    assert missing_characters("Noah 🕊") == ["🕊"]


def test_real_pokemon_artwork_renders():
    catalogue = load_mode_catalogue(POKEMON, ROOT)
    pdf = render_pdf(POKEMON, generate_cards(POKEMON, catalogue, 1))
    assert pdf.startswith(b"%PDF")


# --- The /cards.pdf download ---------------------------------------------------------------


@pytest.fixture
def pdf_client(app_config, tmp_path):
    # 24 real PNGs so Pokémon cards can be made.
    images = app_config["CATALOGUE_DIR"] / "images" / "pokemon"
    lines = ["name,image"]
    for i in range(24):
        png(images / f"mon{i}.png", (200, i * 10, 50, 255))
        lines.append(f"Mon{i},mon{i}.png")
    (images / "pokemon.csv").write_text("\n".join(lines) + "\n")
    return create_app(app_config).test_client()


def test_classic_pdf_download(pdf_client):
    response = pdf_client.get("/cards.pdf?mode=classic&count=2")
    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert "attachment" in response.headers["Content-Disposition"]
    assert "classic-bingo-cards-2.pdf" in response.headers["Content-Disposition"]
    assert page_count(response.data) == 2


def test_pokemon_pdf_download(pdf_client):
    response = pdf_client.get("/cards.pdf?mode=pokemon&count=3")
    assert response.status_code == 200
    assert page_count(response.data) == 3


@pytest.mark.parametrize("count", ["0", "abc", "501", "", "2.5", "²"])
def test_bad_counts_are_refused_with_a_message(pdf_client, count):
    # AE4
    response = pdf_client.get(f"/cards.pdf?mode=classic&count={count}")
    assert response.status_code == 400
    assert "between 1 and 500" in response.get_json()["error"]


def test_missing_count_is_refused(pdf_client):
    assert pdf_client.get("/cards.pdf?mode=classic").status_code == 400


@pytest.mark.parametrize("mode, text", [("bible", "isn't available"), ("nope", "Choose"), ("", "Choose")])
def test_bad_modes_are_refused_with_a_message(pdf_client, mode, text):
    response = pdf_client.get(f"/cards.pdf?mode={mode}&count=2")
    assert response.status_code == 400
    assert text in response.get_json()["error"]


def test_too_small_catalogue_is_refused_with_a_message(client):
    # The shared fixture has only 4 Pokémon.
    response = client.get("/cards.pdf?mode=pokemon&count=1")
    assert response.status_code == 400
    assert "at least 24 entries" in response.get_json()["error"]


def test_home_page_has_the_card_form(client):
    html = client.get("/").get_data(as_text=True)
    assert 'id="cards-form"' in html
    assert '<label for="cards-count"' in html and '<label for="cards-mode"' in html
    assert 'max="500"' in html
    for mode_id in ("bible-en", "bible-ro", "bible-es"):
        assert f'<option value="{mode_id}" disabled>' in html
    assert "Bible · Română (not available)" in html
    assert 'aria-live="polite"' in html
    assert "/static/js/home.js" in html
