"""Bible bingo in every language through every surface, using the real images/bible/bible.csv."""

import re

import pytest

from bingo import create_app
from scripts import build_standalone
from tests.test_card_pdf import all_text, page_count
from tests.test_routes import page_data

# mode id, history folder, a name in that language, browser storage key, default file name
LANGUAGES = [
    ("bible-en", "en", "Moses", "bingo:bible:v1", "bingo_bible.html"),
    ("bible-ro", "ro", "Moise", "bingo:bible-ro:v1", "bingo_bible-ro.html"),
    ("bible-es", "es", "Moisés", "bingo:bible-es:v1", "bingo_bible-es.html"),
]
language = pytest.mark.parametrize("mode_id, folder, moses, storage_key, filename", LANGUAGES)


@pytest.fixture
def client(tmp_path):
    return create_app({"TESTING": True, "HISTORY_DIR": tmp_path / "history"}).test_client()


def test_home_page_offers_every_bible_language(client):
    html = client.get("/").get_data(as_text=True)
    assert 'aria-disabled="true" data-mode="bible"' not in html
    assert "100 to draw · English, Română, Español" in html
    for mode_id, *_ in LANGUAGES:
        assert f'href="/play/{mode_id}"' in html
        assert f'<option value="{mode_id}"' in html and f'<option value="{mode_id}" disabled' not in html


@language
def test_bible_page_is_purple_with_the_book_logo(client, mode_id, folder, moses, storage_key,
                                                 filename):
    html = client.get(f"/play/{mode_id}").get_data(as_text=True)
    assert '<body class="mode-bible">' in html
    assert "stage-placeholder-bible" in html
    assert moses in [item["name"] for item in page_data(html)["catalogue"]]


@language
def test_a_draw_is_saved_under_its_language(client, tmp_path, mode_id, folder, moses, storage_key,
                                            filename):
    draw = client.post(f"/api/{mode_id}/draw").get_json()["draw"]
    assert re.fullmatch(r"/images/bible/pixelart/x8/[a-z0-9-]+\.png", draw["image"])
    assert client.get(draw["image"]).status_code == 200
    (run_file,) = (tmp_path / "history" / "bible" / folder).glob("run_*.csv")
    lines = run_file.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "draw,person,drawn_at"
    assert lines[1].startswith(f"1,{draw['name']},")


@language
def test_cards_print_in_each_language(client, mode_id, folder, moses, storage_key, filename):
    response = client.get(f"/cards.pdf?mode={mode_id}&count=3")
    assert response.status_code == 200
    pdf = response.get_data()
    assert page_count(pdf) == 3
    assert f"{mode_id}-bingo-cards-3.pdf" in response.headers["Content-Disposition"]
    assert all_text(pdf).startswith(f"Bible Bingo · {dict(en='English', ro='Română', es='Español')[folder]}")


@language
def test_standalone_build(tmp_path, mode_id, folder, moses, storage_key, filename):
    assert build_standalone.default_out(mode_id).name == filename
    out = build_standalone.build(mode_id, tmp_path / filename)
    html = out.read_text(encoding="utf-8")
    assert html.count("data:image/png;base64,") == 100  # one picture per person
    data = page_data(html)
    assert moses in [item["name"] for item in data["catalogue"]]
    assert data["storage_key"] == storage_key
    assert not re.search(r"satan|lucifer", html, re.I)
    assert out.stat().st_size < 8 * 1024 * 1024
