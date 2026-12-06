import pytest

from bingo.catalogue import CatalogueError
from bingo.modes import (
    MODES,
    UnknownModeError,
    resolve_mode_id,
    classic_catalogue,
    get_mode,
    load_modes,
    mode_status,
)
from tests.conftest import NAMES


def bible_csv(directory):
    folder = directory / "images" / "bible"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "bible.csv"


def write_bible(directory, rows, header="name,image"):
    """`rows` are tuples of names in the header's columns (or plain English names)."""
    images = bible_csv(directory).parent
    lines = [header]
    for names in rows:
        names = (names,) if isinstance(names, str) else names
        image = f"{names[0].lower()}.png"
        (images / image).write_bytes(b"\x89PNG fake")
        lines.append(",".join([*names, image]))
    (images / "bible.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_modes_are_listed_in_home_page_order():
    assert list(MODES) == ["pokemon", "bible-en", "bible-ro", "bible-es", "classic"]
    assert [m.history_column for m in MODES.values()] == [
        "pokemon", "person", "person", "person", "number"
    ]


def test_bible_languages_share_a_family_but_not_their_progress():
    bibles = [get_mode(m) for m in ("bible-en", "bible-ro", "bible-es")]
    assert {m.family for m in bibles} == {"bible"}
    assert [m.language for m in bibles] == ["English", "Română", "Español"]
    assert [m.name_column for m in bibles] == ["name", "name_ro", "name_es"]
    assert [m.history_path for m in bibles] == ["bible/en", "bible/ro", "bible/es"]
    # English keeps the key it had before languages, so saved standalone games carry on.
    assert [m.storage_key for m in bibles] == ["bingo:bible:v1", "bingo:bible-ro:v1", "bingo:bible-es:v1"]
    assert len({m.csv_path for m in bibles}) == 1


def test_titles():
    assert get_mode("bible-ro").game_title == "Bible Bingo · Română"
    assert get_mode("bible-ro").option_label == "Bible · Română"
    assert get_mode("pokemon").game_title == "Pokémon Bingo"
    assert get_mode("pokemon").option_label == "Pokémon"
    assert (get_mode("classic").family, get_mode("classic").history_path) == ("classic", "classic")


def test_the_old_bible_id_means_english():
    assert resolve_mode_id("bible") == "bible-en"
    assert resolve_mode_id("bible-ro") == "bible-ro"
    assert get_mode("bible") is get_mode("bible-en")


def test_pokemon_keeps_its_original_browser_storage_key():
    assert get_mode("pokemon").storage_key == "pokemon-bingo:v1"
    assert get_mode("classic").storage_key == "bingo:classic:v1"


def test_unknown_mode():
    with pytest.raises(UnknownModeError, match="'nope'"):
        get_mode("nope")


def test_classic_has_75_numbers_in_american_columns():
    catalogue = classic_catalogue()
    assert len(catalogue) == 75
    assert len(set(catalogue.names)) == 75
    assert catalogue.names[:2] == ["B 1", "B 2"]
    assert catalogue.names[-1] == "O 75"
    ranges = {"B": range(1, 16), "I": range(16, 31), "N": range(31, 46),
              "G": range(46, 61), "O": range(61, 76)}
    for item in catalogue:
        letter, number = item.name.split()
        assert item.column == letter
        assert int(number) in ranges[letter]
        assert item.image is None
    assert catalogue.get("B 15").column == "B"
    assert catalogue.get("I 16").column == "I"


def test_classic_is_always_available(tmp_path):
    status = mode_status(get_mode("classic"), tmp_path)
    assert status.available
    assert len(status.catalogue) == 75


def test_pokemon_loads_images_without_columns(catalogue_dir, catalogue_path):
    status = mode_status(get_mode("pokemon"), catalogue_dir)
    assert status.catalogue.names == NAMES
    assert all(item.image is not None and item.column is None for item in status.catalogue)


def test_missing_pokemon_catalogue_still_stops_the_app(tmp_path):
    with pytest.raises(CatalogueError, match="not found"):
        mode_status(get_mode("pokemon"), tmp_path)


@pytest.mark.parametrize("mode_id", ["bible-en", "bible-ro", "bible-es"])
def test_bible_is_coming_soon_without_a_catalogue(catalogue_dir, catalogue_path, mode_id):
    status = mode_status(get_mode(mode_id), catalogue_dir)
    assert not status.available
    assert status.reason is None


def test_each_language_reads_its_own_column_with_the_same_pictures(catalogue_dir, catalogue_path):
    write_bible(catalogue_dir, [("Moses", "Moise", "Moisés"), ("Ruth", "Rut", "Rut")],
                "name,name_ro,name_es,image")
    modes = load_modes(catalogue_dir)
    assert modes["bible-en"].catalogue.names == ["Moses", "Ruth"]
    assert modes["bible-ro"].catalogue.names == ["Moise", "Rut"]
    assert modes["bible-es"].catalogue.names == ["Moisés", "Rut"]  # the same name in two columns is fine
    images = [[item.image for item in modes[m].catalogue] for m in ("bible-en", "bible-ro", "bible-es")]
    assert images[0] == images[1] == images[2]


@pytest.mark.parametrize(
    "header, rows, reason",
    [
        ("name,name_ro,image", [("Moses", "Moise")], "missing name_es"),
        ("name,name_ro,name_es,image", [("Moses", "Moise", "")], "line 2: empty name_es"),
        ("name,name_ro,name_es,image", [("Moses", "Moise", "Rut"), ("Ruth", "Rut", "Rut")],
         "duplicate name 'Rut'"),
    ],
)
def test_a_broken_spanish_column_disables_only_spanish(catalogue_dir, catalogue_path, header, rows,
                                                       reason):
    write_bible(catalogue_dir, rows, header)
    modes = load_modes(catalogue_dir)
    assert not modes["bible-es"].available
    assert reason in modes["bible-es"].reason
    assert modes["bible-en"].available and modes["bible-ro"].available


def test_bible_is_available_once_a_valid_catalogue_exists(catalogue_dir, catalogue_path):
    write_bible(catalogue_dir, ["Moses", "Ruth"])
    status = mode_status(get_mode("bible-en"), catalogue_dir)
    assert status.available
    assert status.catalogue.names == ["Moses", "Ruth"]


def test_broken_bible_catalogue_disables_only_bible(catalogue_dir, catalogue_path):
    bible_csv(catalogue_dir).write_text("name,image\nMoses,nope.png\n")
    modes = load_modes(catalogue_dir)
    for mode_id in ("bible-en", "bible-ro", "bible-es"):
        assert not modes[mode_id].available
    assert "image for 'Moses' not found" in modes["bible-en"].reason
    assert modes["pokemon"].available
    assert modes["classic"].available
