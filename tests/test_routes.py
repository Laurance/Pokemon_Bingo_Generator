import re

import pytest

from bingo import create_app
from bingo.catalogue import CatalogueError
from bingo.game import RunFileError
from tests.conftest import NAMES


def bible_csv(app_config):
    folder = app_config["CATALOGUE_DIR"] / "images" / "bible"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "bible.csv"


def write_bible(app_config, header="name,name_ro,name_es,image", rows=None):
    """A small Bible list in the given languages, reusing a Pokémon picture."""
    rows = rows or ["Moses,Moise,Moisés,../pokemon/pikachu.png", "Ruth,Rut,Rut,../pokemon/eevee.png"]
    bible_csv(app_config).write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")


def page_data(html):
    import json
    import re

    match = re.search(r'<script type="application/json" id="bingo-data">(.*?)</script>', html, re.S)
    return json.loads(match.group(1))


def test_home_lists_the_modes_with_bible_coming_soon(client):
    # AE5
    html = client.get("/").get_data(as_text=True)
    assert 'href="/play/pokemon"' in html
    assert 'href="/play/classic"' in html
    assert "/play/bible" not in html
    assert 'aria-disabled="true" data-mode="bible"' in html
    assert 'id="languages-bible"' not in html  # no chooser when no language can be played
    assert "Coming soon" in html
    assert html.index('data-mode="pokemon"') < html.index('data-mode="bible"') < html.index(
        'data-mode="classic"'
    )


def test_home_survives_a_broken_bible_catalogue(app_config):
    bible_csv(app_config).write_text("name,image\nMoses,no.png\n")
    client = create_app(app_config).test_client()
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Unavailable:" in html and "Moses" in html
    assert client.get("/play/bible-en").status_code == 404
    assert client.get("/play/classic").status_code == 200


def test_a_bad_bible_history_file_disables_only_that_language(app_config):
    write_bible(app_config)
    ro_history = app_config["HISTORY_DIR"] / "bible" / "ro"
    ro_history.mkdir(parents=True)
    (ro_history / "run_001_2026-01-01_00-00-00.csv").write_text(
        "draw,person,drawn_at\n1,Goliat,2026-01-01T00:00:01\n"
    )
    client = create_app(app_config).test_client()
    html = client.get("/").get_data(as_text=True)
    assert "Unavailable:" in html and "Goliat" in html
    assert client.get("/play/bible-ro").status_code == 404
    assert client.get("/play/bible-en").status_code == 200
    assert client.get("/play/bible-es").status_code == 200
    assert client.get("/play/pokemon").status_code == 200


def test_bible_tile_opens_a_language_chooser(app_config):
    write_bible(app_config)
    html = create_app(app_config).test_client().get("/").get_data(as_text=True)
    assert html.count('data-mode="bible"') == 1  # one tile for all three languages
    assert 'data-bs-toggle="modal" data-bs-target="#languages-bible"' in html
    assert 'aria-labelledby="languages-bible-title"' in html and "Choose a language" in html
    links = re.findall(r'href="/play/(bible-\w+)"', html)
    assert links == ["bible-en", "bible-en", "bible-ro", "bible-es"]  # tile, then en, ro, es
    assert "2 to draw · English, Română, Español" in html
    assert "/static/vendor/bootstrap/bootstrap.bundle.min.js" in html


def test_an_unavailable_language_is_disabled_in_the_chooser(app_config):
    write_bible(app_config, "name,name_ro,image", ["Moses,Moise,../pokemon/pikachu.png"])
    html = create_app(app_config).test_client().get("/").get_data(as_text=True)
    assert '/play/bible-ro"' in html and "/play/bible-es" not in html
    assert re.search(r'<button[^>]*disabled data-mode="bible-es">Español</button>', html)
    assert "Unavailable: bible.csv: header must include name_es" in html


def test_without_english_the_tile_falls_back_to_the_first_playable_language(app_config):
    write_bible(app_config, "name,name_ro,image", ["Moses,Moise,../pokemon/missing.png"])
    write_bible(app_config, "name_ro,image", ["Moise,../pokemon/pikachu.png"])
    html = create_app(app_config).test_client().get("/").get_data(as_text=True)
    assert 'href="/play/bible-ro" data-mode="bible"' in html


def test_romanian_page_shows_romanian_names_with_the_same_pictures(app_config):
    write_bible(app_config)
    client = create_app(app_config).test_client()
    en = page_data(client.get("/play/bible-en").get_data(as_text=True))
    html = client.get("/play/bible-ro").get_data(as_text=True)
    ro = page_data(html)
    assert "<title>Bible Bingo · Română</title>" in html
    assert '<body class="mode-bible">' in html and "stage-placeholder-bible" in html
    assert [i["name"] for i in ro["catalogue"]] == ["Moise", "Rut"]
    assert [i["image"] for i in ro["catalogue"]] == [i["image"] for i in en["catalogue"]]
    assert ro["storage_key"] == "bingo:bible-ro:v1" and en["storage_key"] == "bingo:bible:v1"


def test_each_language_keeps_its_own_history(app_config):
    write_bible(app_config)
    client = create_app(app_config).test_client()
    drawn = client.post("/api/bible-ro/draw").get_json()["draw"]["name"]
    history = app_config["HISTORY_DIR"] / "bible"
    (ro_run,) = (history / "ro").glob("run_*.csv")
    assert ro_run.read_text(encoding="utf-8").splitlines()[1].startswith(f"1,{drawn},")
    assert drawn in {"Moise", "Rut"}
    for other in ("en", "es"):
        (run,) = (history / other).glob("run_*.csv")
        assert run.read_text(encoding="utf-8").splitlines() == ["draw,person,drawn_at"]


def test_old_bible_links_still_reach_the_english_game(app_config):
    write_bible(app_config)
    client = create_app(app_config).test_client()
    response = client.get("/play/bible")
    assert response.status_code == 308 and response.headers["Location"].endswith("/play/bible-en")
    draw = client.post("/api/bible/draw").get_json()["draw"]  # a page left open during the upgrade
    assert draw["name"] in {"Moses", "Ruth"}
    assert client.get("/api/bible-en/state").get_json()["draws"][0]["name"] == draw["name"]
    pdf = client.get("/cards.pdf?mode=bible&count=1")
    assert pdf.status_code == 400  # two people aren't enough for a card, but the alias resolved
    assert "at least" in pdf.get_json()["error"]


def test_old_bible_history_carries_on_as_english(app_config):
    write_bible(app_config)
    old = app_config["HISTORY_DIR"] / "bible"
    old.mkdir(parents=True)
    (old / "run_004_2026-12-04_10-00-00.csv").write_text(
        "draw,person,drawn_at\n1,Ruth,2026-12-04T10:00:01\n", encoding="utf-8"
    )
    client = create_app(app_config).test_client()
    state = client.get("/api/bible-en/state").get_json()
    assert state["run"] == 4 and [d["name"] for d in state["draws"]] == ["Ruth"]
    assert (old / "en" / "run_004_2026-12-04_10-00-00.csv").is_file()


def test_a_bad_pokemon_history_file_still_stops_the_app(app_config):
    pokemon_history = app_config["HISTORY_DIR"] / "pokemon"
    pokemon_history.mkdir(parents=True)
    (pokemon_history / "run_001_2026-01-01_00-00-00.csv").write_text(
        "draw,pokemon,drawn_at\n1,Mewtwo,2026-01-01T00:00:01\n"
    )
    with pytest.raises(RunFileError, match="Mewtwo"):
        create_app(app_config)


def test_game_page_renders_controls_and_embedded_state(client):
    response = client.get("/play/pokemon")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'id="generate-btn"' in html
    assert 'id="reset-btn"' in html
    assert "<h1 class=\"h3 mb-0 fw-bold\">Pokémon Bingo</h1>" in html
    assert 'href="/"' in html
    data = page_data(html)
    assert data["mode"] == "server"
    assert data["game_mode"] == "pokemon"
    assert data["api"] == {"draw": "/api/pokemon/draw", "reset": "/api/pokemon/reset"}
    assert data["history_column"] == "pokemon"
    assert data["catalogue"][0] == {"name": "Pikachu", "image": "/images/pokemon/pikachu.png"}


def test_classic_page_has_text_items(client):
    html = client.get("/play/classic").get_data(as_text=True)
    assert "Classic Bingo" in html
    data = page_data(html)
    assert len(data["catalogue"]) == 75
    assert data["catalogue"][0] == {"name": "B 1", "image": None}
    assert data["history_column"] == "number"
    assert data["storage_key"] == "bingo:classic:v1"


@pytest.mark.parametrize("mode_id", ["pokemon", "classic"])
def test_game_page_carries_its_game_for_colours_and_logo(client, mode_id):
    html = client.get(f"/play/{mode_id}").get_data(as_text=True)
    assert f'<body class="mode-{mode_id}">' in html
    assert f'class="stage-placeholder stage-placeholder-{mode_id}"' in html


@pytest.mark.parametrize(
    "url", ["/play/bible-en", "/play/nope", "/api/nope/state", "/api/bible/state", "/api/bible-ro/state"]
)
def test_unknown_or_unavailable_modes_are_not_found(client, url):
    assert client.get(url).status_code == 404


def test_unavailable_mode_post_is_not_found(client):
    assert client.post("/api/bible-en/draw").status_code == 404


def test_game_page_runs_in_server_mode_with_linked_assets(client):
    html = client.get("/play/pokemon").get_data(as_text=True)
    assert "/static/js/app.js" in html
    assert "/static/vendor/bootstrap/bootstrap.min.css" in html
    # Standalone-only pieces stay out of the Flask page.
    assert 'id="download-btn"' not in html
    assert 'id="storage-notice"' not in html
    assert "local-game" not in html
    assert "history file stays saved" in html


def test_classic_draw_is_text_and_separate_from_pokemon(client):
    # AE1
    client.post("/api/pokemon/draw")
    body = client.post("/api/classic/draw").get_json()
    assert body["draw"]["image"] is None
    letter, number = body["draw"]["name"].split()
    assert letter in "BINGO" and 1 <= int(number) <= 75
    assert body["state"]["total"] == 75
    assert len(client.get("/api/pokemon/state").get_json()["draws"]) == 1
    assert len(client.get("/api/classic/state").get_json()["draws"]) == 1


def test_draw_returns_pokemon_and_state(client):
    response = client.post("/api/pokemon/draw")
    assert response.status_code == 200
    body = response.get_json()
    draw = body["draw"]
    assert draw["name"] in NAMES
    assert draw["image"] == f"/images/pokemon/{draw['name'].lower()}.png"
    assert draw["number"] == 1
    assert body["state"]["remaining"] == 3
    assert body["state"]["draws"] == [draw]
    assert body["state"]["complete"] is False


def test_draw_until_complete_then_409(client):
    # AE1
    for _ in range(len(NAMES) - 1):
        client.post("/api/pokemon/draw")
    last = client.post("/api/pokemon/draw").get_json()
    assert last["state"]["complete"] is True

    response = client.post("/api/pokemon/draw")
    assert response.status_code == 409
    body = response.get_json()
    assert "reset" in body["error"]
    assert len(body["state"]["draws"]) == len(NAMES)


def test_reset_clears_state_and_increments_run(client):
    # AE2
    for _ in range(2):
        client.post("/api/pokemon/draw")
    before = client.get("/api/pokemon/state").get_json()

    response = client.post("/api/pokemon/reset")
    assert response.status_code == 200
    after = response.get_json()
    assert after["draws"] == [] and after["remaining"] == 4
    assert after["run"] == before["run"] + 1
    assert client.get("/api/pokemon/state").get_json() == after


def test_reset_before_any_draw_changes_nothing(client):
    before = client.get("/api/pokemon/state").get_json()
    response = client.post("/api/pokemon/reset")
    assert response.status_code == 200
    assert response.get_json() == before


def test_state_unchanged_when_no_action_is_sent(client):
    # AE3: Reset -> No is client-only, so the server state must not move on its own.
    client.post("/api/pokemon/draw")
    assert client.get("/api/pokemon/state").get_json() == client.get("/api/pokemon/state").get_json()


def test_draw_and_reset_reject_get(client):
    assert client.get("/api/pokemon/draw").status_code == 405
    assert client.get("/api/pokemon/reset").status_code == 405


def test_serves_images(client):
    response = client.get("/images/pokemon/pikachu.png")
    assert response.status_code == 200
    assert response.data == b"\x89PNG fake"


@pytest.mark.parametrize(
    "url", ["/images/../app.py", "/images/%2e%2e/app.py", "/images/missing.png"]
)
def test_image_route_does_not_escape_images_dir(client, url):
    response = client.get(url)
    assert response.status_code == 404
    assert b"Pikachu" not in response.data


def test_image_route_serves_only_game_pictures(app_config):
    client = create_app(app_config).test_client()
    for url in [
        "/images/pokemon/pokemon.csv",
        "/images/POKEMON/pokemon.CSV",
    ]:
        assert client.get(url).status_code == 404, url
    assert client.get("/images/pokemon/pikachu.png").status_code == 200


def test_restart_resumes_history(app_config):
    first = create_app(app_config).test_client()
    names = [first.post("/api/pokemon/draw").get_json()["draw"]["name"] for _ in range(2)]

    resumed = create_app(app_config).test_client().get("/api/pokemon/state").get_json()
    assert [d["name"] for d in resumed["draws"]] == names


def test_rejects_images_outside_images_dir(app_config, tmp_path):
    other = tmp_path / "elsewhere"
    other.mkdir()
    with pytest.raises(CatalogueError, match="must be inside"):
        create_app({**app_config, "IMAGES_DIR": other})


def test_rejects_cross_site_posts(client):
    client.post("/api/pokemon/draw")
    before = client.get("/api/pokemon/state").get_json()
    assert client.post("/api/pokemon/reset", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/pokemon/draw", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/pokemon/state").get_json() == before


def test_allows_same_origin_posts(client):
    response = client.post("/api/pokemon/draw", headers={"Origin": "http://localhost"})
    assert response.status_code == 200


def test_migrates_old_history_on_start(app_config):
    history = app_config["HISTORY_DIR"]
    history.mkdir()
    (history / "run_001_2026-10-11_15-30-00.csv").write_text(
        "draw,pokemon,drawn_at\n1,Eevee,2026-10-11T15:31:00\n", encoding="utf-8"
    )
    client = create_app(app_config).test_client()
    state = client.get("/api/pokemon/state").get_json()
    assert [d["name"] for d in state["draws"]] == ["Eevee"]
    assert (history / "pokemon" / "run_001_2026-10-11_15-30-00.csv").exists()


def test_rejects_cross_site_classic_posts(client):
    response = client.post("/api/classic/draw", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
