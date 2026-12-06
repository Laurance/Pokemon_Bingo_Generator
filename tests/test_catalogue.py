from pathlib import Path

import pytest

from bingo.catalogue import CatalogueError, load_catalogue
from tests.conftest import NAMES

ROOT = Path(__file__).resolve().parent.parent


def write_csv(tmp_path, text):
    path = tmp_path / "pokemon.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_loads_pokemon_in_file_order_with_resolved_images(catalogue_path):
    catalogue = load_catalogue(catalogue_path)
    assert catalogue.names == NAMES
    assert len(catalogue) == 4
    pikachu = catalogue.get("Pikachu")
    assert pikachu.image == (catalogue_path.parent / "pikachu.png").resolve()
    assert "Eevee" in catalogue and "Mew" not in catalogue


def test_ignores_blank_lines_and_surrounding_whitespace(catalogue_path):
    catalogue_path.write_text(
        " name , image \n  Pikachu ,  pikachu.png \n\n , \nEevee,eevee.png\n\n\n",
        encoding="utf-8",
    )
    assert load_catalogue(catalogue_path).names == ["Pikachu", "Eevee"]


def test_missing_file(tmp_path):
    with pytest.raises(CatalogueError, match="not found"):
        load_catalogue(tmp_path / "nope.csv")


def test_missing_image_column(tmp_path):
    path = write_csv(tmp_path, "pokemon\nPikachu\n")
    with pytest.raises(CatalogueError, match="missing name, image"):
        load_catalogue(path)


def test_empty_name(catalogue_path):
    catalogue_path.write_text("name,image\n,pikachu.png\n", encoding="utf-8")
    with pytest.raises(CatalogueError, match="line 2: empty name"):
        load_catalogue(catalogue_path)


def test_duplicate_name(catalogue_path):
    catalogue_path.write_text(
        "name,image\nPikachu,pikachu.png\nPikachu,eevee.png\n", encoding="utf-8"
    )
    with pytest.raises(CatalogueError, match="line 3: duplicate name 'Pikachu'"):
        load_catalogue(catalogue_path)


def test_missing_image_value(catalogue_path):
    catalogue_path.write_text("name,image\nPikachu\n", encoding="utf-8")
    with pytest.raises(CatalogueError, match="line 2: no image for 'Pikachu'"):
        load_catalogue(catalogue_path)


def test_image_file_not_found(catalogue_path):
    catalogue_path.write_text("name,image\nMew,mew.png\n", encoding="utf-8")
    with pytest.raises(CatalogueError, match="line 2: image for 'Mew' not found: mew.png"):
        load_catalogue(catalogue_path)


def test_header_only(tmp_path):
    with pytest.raises(CatalogueError, match="nothing listed"):
        load_catalogue(write_csv(tmp_path, "name,image\n"))


def test_real_catalogue_has_24_pokemon():
    catalogue = load_catalogue(ROOT / "images" / "pokemon" / "pokemon.csv")
    assert len(catalogue) == 24
    assert "Cleffa" in catalogue


def test_accepts_utf8_bom_from_excel(catalogue_path):
    text = catalogue_path.read_text(encoding="utf-8")
    catalogue_path.write_text("﻿" + text, encoding="utf-8")
    assert load_catalogue(catalogue_path).names == NAMES


def test_repo_catalogue_images_live_in_images_pokemon():
    catalogue = load_catalogue(ROOT / "images" / "pokemon" / "pokemon.csv")
    assert len(catalogue) == 24
    assert all(p.image.parent == ROOT / "images" / "pokemon" for p in catalogue)
