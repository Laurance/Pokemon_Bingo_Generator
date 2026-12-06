import json
import re

import pytest

from scripts import build_standalone
from tests.conftest import NAMES


def embedded_data(html):
    match = re.search(r'<script type="application/json" id="bingo-data">(.*?)</script>', html, re.S)
    assert match, "bingo-data block missing"
    return json.loads(match.group(1))


@pytest.fixture
def built(catalogue_path, catalogue_dir, tmp_path):
    out = build_standalone.build(
        "pokemon", tmp_path / "dist" / "bingo_pokemon.html", catalogue_dir
    )
    return out.read_text(encoding="utf-8")


@pytest.fixture
def built_classic(tmp_path):
    out = build_standalone.build("classic", tmp_path / "bingo_classic.html", tmp_path)
    return out.read_text(encoding="utf-8")


def test_build_embeds_every_pokemon_as_a_data_uri(built):
    data = embedded_data(built)
    assert data["mode"] == "standalone"
    assert data["game_mode"] == "pokemon"
    assert data["storage_key"] == "pokemon-bingo:v1"
    assert data["history_column"] == "pokemon"
    assert data["state"] is None
    assert [p["name"] for p in data["catalogue"]] == NAMES
    assert all(p["image"].startswith("data:image/png;base64,") for p in data["catalogue"])


def test_build_is_fully_offline(built):
    # No asset is fetched from disk paths or the network.
    refs = re.findall(r'\b(?:src|href)="([^"]*)"', built)
    assert all(not ref.startswith(("/", "http", "static", "images")) for ref in refs), refs
    assert "<link rel=\"stylesheet\"" not in built
    assert "url_for" not in built


def test_build_includes_standalone_controls_and_scripts(built):
    assert 'id="download-btn"' in built
    assert 'id="storage-notice"' in built
    assert "root.LocalGame = api" in built
    assert "localSource" in built
    assert "stays saved in this browser" in built
    assert "history file stays saved" not in built


def test_inline_scripts_cannot_close_early(built):
    bodies = re.findall(r"<script>(.*?)</script>", built, re.S)
    assert len(bodies) == 3
    for body in bodies:
        assert "</script" not in body


def test_inline_script_escaping():
    assert build_standalone.inline_script('x="</script>"') == 'x="<\\/script>"'


def test_bad_catalogue_fails_without_writing(catalogue_path, tmp_path, capsys):
    (catalogue_path.parent / "eevee.png").unlink()
    out = tmp_path / "dist" / "bingo.html"
    code = build_standalone.main(["--mode", "pokemon", "--csv", str(catalogue_path), "--out", str(out)])
    assert code == 1
    assert "eevee.png" in capsys.readouterr().err
    assert not out.exists()


def test_duplicate_name_fails(catalogue_path, tmp_path, capsys):
    with catalogue_path.open("a", encoding="utf-8") as fh:
        fh.write("Pikachu,pikachu.png\n")
    code = build_standalone.main(["--mode", "pokemon", "--csv", str(catalogue_path), "--out", str(tmp_path / "o.html")])
    assert code == 1
    assert "duplicate name 'Pikachu'" in capsys.readouterr().err


def test_unsupported_image_type_names_the_file(catalogue_path, tmp_path, capsys):
    images = catalogue_path.parent
    (images / "togepi.bmp").write_bytes(b"BM")
    text = catalogue_path.read_text(encoding="utf-8").replace("togepi.png", "togepi.bmp")
    catalogue_path.write_text(text, encoding="utf-8")
    code = build_standalone.main(["--mode", "pokemon", "--csv", str(catalogue_path), "--out", str(tmp_path / "o.html")])
    assert code == 1
    assert "togepi.bmp" in capsys.readouterr().err


def test_rebuild_overwrites(catalogue_path, tmp_path, capsys):
    out = tmp_path / "bingo.html"
    assert build_standalone.main(["--mode", "pokemon", "--csv", str(catalogue_path), "--out", str(out)]) == 0
    assert build_standalone.main(["--mode", "pokemon", "--csv", str(catalogue_path), "--out", str(out)]) == 0
    assert "Built" in capsys.readouterr().out
    assert sorted(p.name for p in tmp_path.iterdir() if p.suffix in {".html", ".tmp"}) == ["bingo.html"]


def test_pokemon_page_has_no_home_link_or_card_form(built):
    assert 'id="home-link"' not in built
    assert "cards.pdf" not in built
    assert "<title>Pokémon Bingo</title>" in built


def test_classic_build_embeds_75_text_numbers(built_classic):
    # R17, R18
    data = embedded_data(built_classic)
    assert data["game_mode"] == "classic"
    assert len(data["catalogue"]) == 75
    assert all(item["image"] is None for item in data["catalogue"])
    assert data["storage_key"] == "bingo:classic:v1"
    assert data["history_column"] == "number"
    assert "data:image/png" not in built_classic
    assert "Classic Bingo" in built_classic
    refs = re.findall(r'\b(?:src|href)="([^"]*)"', built_classic)
    assert all(not ref.startswith(("/", "http", "static", "images")) for ref in refs), refs


def test_default_output_is_named_after_the_mode(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(build_standalone, "ROOT", tmp_path)
    assert build_standalone.main(["--mode", "classic", "--catalogue-dir", str(tmp_path)]) == 0
    assert (tmp_path / "dist" / "bingo_classic.html").exists()
    assert "bingo_classic.html" in capsys.readouterr().out


@pytest.mark.parametrize(
    "mode_id, name",
    [("bible", "bingo_bible.html"), ("bible-en", "bingo_bible.html"),
     ("bible-ro", "bingo_bible-ro.html"), ("bible-es", "bingo_bible-es.html")],
)
def test_bible_files_are_named_per_language_and_english_keeps_its_name(mode_id, name):
    assert build_standalone.default_out(mode_id).name == name


def test_a_romanian_build_from_a_custom_csv_uses_romanian_names(catalogue_path, tmp_path):
    csv = catalogue_path.parent / "bible.csv"
    csv.write_text("name,name_ro,image\nMoses,Moise,pikachu.png\nRuth,Rut,eevee.png\n",
                   encoding="utf-8")
    out = build_standalone.build("bible-ro", tmp_path / "ro.html", csv_path=csv)
    html = out.read_text(encoding="utf-8")
    data = embedded_data(html)
    assert [item["name"] for item in data["catalogue"]] == ["Moise", "Rut"]
    assert data["storage_key"] == "bingo:bible-ro:v1"
    assert "<title>Bible Bingo · Română</title>" in html


def test_bible_without_a_catalogue_fails_without_writing(tmp_path, capsys):
    # AE5, R19
    out = tmp_path / "bingo_bible.html"
    code = build_standalone.main(
        ["--mode", "bible", "--catalogue-dir", str(tmp_path), "--out", str(out)]
    )
    assert code == 1
    assert "add images/bible/bible.csv" in capsys.readouterr().err
    assert not out.exists()


def test_mode_is_required(capsys):
    with pytest.raises(SystemExit) as excinfo:
        build_standalone.main([])
    assert excinfo.value.code == 2
    assert "--mode" in capsys.readouterr().err
