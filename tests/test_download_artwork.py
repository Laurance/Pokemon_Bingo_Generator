import json

import pytest

from scripts import download_artwork

SPECIES = "https://pokeapi.co/api/v2/pokemon-species/{}"
POKEMON = "https://pokeapi.co/api/v2/pokemon/{}"
ART = "https://img.example/{}.png"


@pytest.fixture
def fake_api(monkeypatch):
    """Stub PokeAPI: known names resolve to artwork; anything else is a 404."""
    known = {"pikachu", "aegislash"}
    calls = []

    def fetch(url):
        calls.append(url)
        for name in known:
            if url == SPECIES.format(name):
                varieties = [
                    {"is_default": False, "pokemon": {"url": POKEMON.format(name + "-alt")}},
                    {"is_default": True, "pokemon": {"url": POKEMON.format(name)}},
                ]
                return json.dumps({"varieties": varieties}).encode()
            if url == POKEMON.format(name):
                art = {"official-artwork": {"front_default": ART.format(name)}}
                return json.dumps({"sprites": {"other": art}}).encode()
            if url == ART.format(name):
                return f"png:{name}".encode()
        raise download_artwork.urllib.error.HTTPError(url, 404, "Not Found", None, None)

    monkeypatch.setattr(download_artwork, "fetch", fetch)
    return calls


def setup_csv(tmp_path, names):
    path = tmp_path / "pokemon.csv"
    path.write_text("pokemon\n" + "\n".join(names) + "\n", encoding="utf-8")
    return path


def run(tmp_path, csv_path):
    return download_artwork.main(["--csv", str(csv_path), "--images", str(tmp_path / "images")])


def test_downloads_images_and_rewrites_csv(tmp_path, fake_api):
    csv_path = setup_csv(tmp_path, ["Pikachu", "Aegislash"])
    assert run(tmp_path, csv_path) == 0
    assert (tmp_path / "images" / "pikachu.png").read_bytes() == b"png:pikachu"
    assert (tmp_path / "images" / "aegislash.png").read_bytes() == b"png:aegislash"
    assert csv_path.read_text(encoding="utf-8").splitlines() == [
        "name,image",
        "Pikachu,images/pikachu.png",
        "Aegislash,images/aegislash.png",
    ]


def test_keeps_existing_image(tmp_path, fake_api):
    csv_path = setup_csv(tmp_path, ["Pikachu"])
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "pikachu.png").write_bytes(b"hand-picked")

    assert run(tmp_path, csv_path) == 0
    assert (tmp_path / "images" / "pikachu.png").read_bytes() == b"hand-picked"
    assert fake_api == []
    assert "Pikachu,images/pikachu.png" in csv_path.read_text(encoding="utf-8")


def test_rerun_on_rewritten_csv_is_idempotent(tmp_path, fake_api):
    csv_path = setup_csv(tmp_path, ["Pikachu"])
    run(tmp_path, csv_path)
    first = csv_path.read_text(encoding="utf-8")
    assert run(tmp_path, csv_path) == 0
    assert csv_path.read_text(encoding="utf-8") == first


def test_unknown_pokemon_fails_and_leaves_csv_unchanged(tmp_path, fake_api, capsys):
    csv_path = setup_csv(tmp_path, ["Pikachu", "Missingno"])
    before = csv_path.read_text(encoding="utf-8")

    assert run(tmp_path, csv_path) == 1
    assert "Missingno" in capsys.readouterr().err
    assert csv_path.read_text(encoding="utf-8") == before


def test_missing_artwork_url_fails(tmp_path, monkeypatch, capsys):
    def fetch(url):
        if "species" in url:
            return json.dumps({"varieties": [{"is_default": True, "pokemon": {"url": "p"}}]}).encode()
        return json.dumps({"sprites": {"other": {"official-artwork": {"front_default": None}}}}).encode()

    monkeypatch.setattr(download_artwork, "fetch", fetch)
    csv_path = setup_csv(tmp_path, ["Pikachu"])
    assert run(tmp_path, csv_path) == 1
    assert "no official artwork for Pikachu" in capsys.readouterr().err


def test_keeps_custom_image_path_already_in_csv(tmp_path, fake_api):
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "pika_custom.jpg").write_bytes(b"custom")
    csv_path = tmp_path / "pokemon.csv"
    csv_path.write_text("name,image\nPikachu,images/pika_custom.jpg\nAegislash,\n", encoding="utf-8")

    assert run(tmp_path, csv_path) == 0
    assert csv_path.read_text(encoding="utf-8").splitlines() == [
        "name,image",
        "Pikachu,images/pika_custom.jpg",
        "Aegislash,images/aegislash.png",
    ]
    assert not (tmp_path / "images" / "pikachu.png").exists()


def test_network_timeout_fails_cleanly(tmp_path, monkeypatch, capsys):
    def fetch(url):
        raise TimeoutError("timed out")

    monkeypatch.setattr(download_artwork, "fetch", fetch)
    assert run(tmp_path, setup_csv(tmp_path, ["Pikachu"])) == 1
    assert "timed out" in capsys.readouterr().err


def test_defaults_use_the_csv_inside_images_pokemon(tmp_path, fake_api, monkeypatch):
    monkeypatch.setattr(download_artwork, "ROOT", tmp_path)
    folder = tmp_path / "images" / "pokemon"
    folder.mkdir(parents=True)
    setup_csv(folder, ["Pikachu"])
    assert download_artwork.main([]) == 0
    assert (folder / "pikachu.png").read_bytes() == b"png:pikachu"
    assert "Pikachu,pikachu.png" in (folder / "pokemon.csv").read_text()
