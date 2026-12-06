import csv
from collections import Counter
from datetime import datetime

import pytest

from bingo.game import (
    GameCompleteError,
    GameStore,
    RunFileError,
    header,
    migrate_history,
    move_run_files,
)
from bingo.modes import classic_catalogue
from tests.conftest import NAMES


def rows(path):
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh))


def run_files(history_dir):
    return sorted(p.name for p in history_dir.iterdir())


def test_fresh_history_starts_run_1_with_header(catalogue, history_dir, clock):
    store = GameStore(catalogue, history_dir, clock)
    state = store.state()
    assert state.run_number == 1
    assert state.run_file == "run_001_2026-10-11_15-30-00.csv"
    assert state.draws == () and state.remaining == 4 and not state.complete
    assert rows(history_dir / state.run_file) == [header("pokemon")]


def test_draw_appends_row(catalogue, history_dir, clock):
    store = GameStore(catalogue, history_dir, clock)
    draw, state = store.draw()
    assert draw.number == 1 and draw.item.name in NAMES
    assert draw.drawn_at == "2026-10-11T15:30:01"
    assert state.remaining == 3
    assert rows(history_dir / state.run_file)[1] == ["1", draw.item.name, draw.drawn_at]


def test_full_game_draws_every_pokemon_once(catalogue, history_dir):
    store = GameStore(catalogue, history_dir)
    names = [store.draw()[0].item.name for _ in NAMES]
    assert sorted(names) == sorted(NAMES)


def test_last_draw_completes_game_and_further_draws_fail(catalogue, history_dir):
    # AE1: with all but one drawn, the next draw returns the last one and completes the game.
    store = GameStore(catalogue, history_dir)
    for _ in range(len(NAMES) - 1):
        store.draw()
    remaining = set(NAMES) - {d.item.name for d in store.state().draws}
    draw, state = store.draw()
    assert {draw.item.name} == remaining
    assert state.complete and state.remaining == 0

    path = history_dir / state.run_file
    before = path.read_bytes()
    with pytest.raises(GameCompleteError):
        store.draw()
    assert path.read_bytes() == before


def test_reset_keeps_old_run_and_starts_new_one(catalogue, history_dir, clock):
    # AE2: the reset game's file keeps its rows; the next draw goes to the new run.
    store = GameStore(catalogue, history_dir, clock)
    for _ in range(3):
        store.draw()
    old_file = store.state().run_file

    state = store.reset()
    assert state.run_number == 2 and state.draws == () and state.remaining == 4
    assert len(rows(history_dir / old_file)) == 4
    assert rows(history_dir / state.run_file) == [header("pokemon")]

    store.draw()
    assert len(rows(history_dir / state.run_file)) == 2
    assert len(rows(history_dir / old_file)) == 4


def test_restart_resumes_current_game(catalogue, history_dir):
    # AE4: a new store on the same folder sees the same draws; the next draw is row N+1.
    store = GameStore(catalogue, history_dir)
    first = [store.draw()[0] for _ in range(2)]

    resumed = GameStore(catalogue, history_dir)
    state = resumed.state()
    assert [d.item.name for d in state.draws] == [d.item.name for d in first]
    assert [d.drawn_at for d in state.draws] == [d.drawn_at for d in first]

    draw, state = resumed.draw()
    assert draw.number == 3
    assert run_files(history_dir) == [state.run_file]
    assert rows(history_dir / state.run_file)[3][0] == "3"


def test_resumes_completed_game_as_complete(catalogue, history_dir):
    store = GameStore(catalogue, history_dir)
    for _ in NAMES:
        store.draw()
    assert GameStore(catalogue, history_dir).state().complete


def test_reset_without_draws_then_restart_resumes_new_run(catalogue, history_dir, clock):
    store = GameStore(catalogue, history_dir, clock)
    store.draw()
    new_run = store.reset()
    resumed = GameStore(catalogue, history_dir, clock).state()
    assert resumed.run_number == 2 and resumed.run_file == new_run.run_file
    assert resumed.draws == ()


def test_run_number_continues_after_gaps_and_ignores_other_files(catalogue, history_dir):
    history_dir.mkdir()
    (history_dir / "run_002_2026-01-01_10-00-00.csv").write_text("draw,pokemon,drawn_at\n")
    (history_dir / "run_007_2026-02-01_10-00-00.csv").write_text("draw,pokemon,drawn_at\n")
    (history_dir / "run_099_notes.csv").write_text("not a run")
    (history_dir / "README.txt").write_text("hello")

    store = GameStore(catalogue, history_dir, lambda: datetime(2026, 3, 4, 5, 6, 7))
    assert store.state().run_number == 7
    store.draw()
    assert store.reset().run_file == "run_008_2026-03-04_05-06-07.csv"


def test_reset_with_nothing_drawn_keeps_the_same_game(catalogue, history_dir, clock):
    store = GameStore(catalogue, history_dir, clock)
    before = store.state()
    assert store.reset() == before
    assert run_files(history_dir) == [before.run_file]  # no empty run file left behind


def write_run(history_dir, text):
    history_dir.mkdir(exist_ok=True)
    path = history_dir / "run_001_2026-10-11_15-30-00.csv"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "body, message",
    [
        ("1,Mew,2026-10-11T15:31:00\n", "'Mew' is not in the catalogue"),
        ("1,Pikachu,t\n2,Pikachu,t\n", "'Pikachu' drawn twice"),
        ("1,Pikachu,t\n3,Eevee,t\n", "out of order"),
        ("1,Pikachu\n", "expected 3 columns"),
    ],
)
def test_corrupt_run_file_raises_naming_file(catalogue, history_dir, body, message):
    path = write_run(history_dir, "draw,pokemon,drawn_at\n" + body)
    before = path.read_bytes()
    with pytest.raises(RunFileError, match=message) as excinfo:
        GameStore(catalogue, history_dir)
    assert path.name in str(excinfo.value)
    assert path.read_bytes() == before


@pytest.mark.parametrize("text", ["", "name,image\n"])
def test_run_file_with_bad_header_raises(catalogue, history_dir, text):
    write_run(history_dir, text)
    with pytest.raises(RunFileError, match="expected header"):
        GameStore(catalogue, history_dir)


def test_every_pokemon_can_be_the_first_pick(catalogue, history_dir):
    # Guards against an off-by-one pool: over 200 games each of 4 names should lead at least once
    # (chance of a miss with a fair pick is about 4 * 0.75**200).
    store = GameStore(catalogue, history_dir)
    firsts = Counter()
    for _ in range(200):
        firsts[store.draw()[0].item.name] += 1
        store.reset()
    assert set(firsts) == set(NAMES)


# --- Modes -------------------------------------------------------------------------------


def test_classic_store_draws_all_75_without_repeats(history_dir, clock):
    store = GameStore(classic_catalogue(), history_dir, clock, column="number")
    names = [store.draw()[0].item.name for _ in range(75)]
    assert len(set(names)) == 75
    with pytest.raises(GameCompleteError):
        store.draw()
    path = history_dir / store.state().run_file
    assert rows(path)[0] == ["draw", "number", "drawn_at"]
    assert len(rows(path)) == 76


def test_stores_for_different_modes_keep_separate_games(catalogue, history_dir, clock):
    pokemon = GameStore(catalogue, history_dir / "pokemon", clock)
    classic = GameStore(classic_catalogue(), history_dir / "classic", clock, column="number")
    for _ in range(2):
        pokemon.draw()
    classic.draw()
    assert len(GameStore(catalogue, history_dir / "pokemon").state().draws) == 2
    resumed = GameStore(classic_catalogue(), history_dir / "classic", column="number")
    assert len(resumed.state().draws) == 1


def test_classic_store_rejects_a_pokemon_header(history_dir):
    history_dir.mkdir()
    (history_dir / "run_001_2026-10-11_15-30-00.csv").write_text("draw,pokemon,drawn_at\n")
    with pytest.raises(RunFileError, match="run_001.*expected header draw,number,drawn_at"):
        GameStore(classic_catalogue(), history_dir, column="number")


# --- Migrating the pre-mode history folder -----------------------------------------------


def old_run(history_dir, number, draws=()):
    history_dir.mkdir(exist_ok=True)
    path = history_dir / f"run_{number:03d}_2026-10-11_15-30-0{number}.csv"
    lines = ["draw,pokemon,drawn_at"]
    lines += [f"{i},{name},2026-10-11T15:31:0{i}" for i, name in enumerate(draws, start=1)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_migration_moves_old_runs_and_the_game_resumes(catalogue, history_dir):
    old_run(history_dir, 1, ["Pikachu"])
    old_run(history_dir, 2, ["Eevee", "Togepi"])
    moved = move_run_files(history_dir, history_dir / "pokemon")
    assert [p.name for p in moved] == [
        "run_001_2026-10-11_15-30-01.csv",
        "run_002_2026-10-11_15-30-02.csv",
    ]
    state = GameStore(catalogue, history_dir / "pokemon").state()
    assert state.run_number == 2
    assert [d.item.name for d in state.draws] == ["Eevee", "Togepi"]


def test_migration_leaves_other_files_alone(history_dir):
    old_run(history_dir, 1)
    (history_dir / "pokemon-bingo-cards.pdf").write_bytes(b"%PDF")
    (history_dir / "notes.csv").write_text("x")
    move_run_files(history_dir, history_dir / "pokemon")
    assert run_files(history_dir) == ["notes.csv", "pokemon", "pokemon-bingo-cards.pdf"]


def test_migration_finishes_a_partial_move_without_overwriting(history_dir):
    old_run(history_dir, 1)
    old_run(history_dir, 2)
    move_run_files(history_dir, history_dir / "pokemon")
    old_run(history_dir, 3)  # left behind, e.g. a move that failed part-way
    clash = old_run(history_dir, 1, ["Pikachu"])  # same name as one already moved
    move_run_files(history_dir, history_dir / "pokemon")
    assert run_files(history_dir / "pokemon") == [
        "run_001_2026-10-11_15-30-01.csv",
        "run_002_2026-10-11_15-30-02.csv",
        "run_003_2026-10-11_15-30-03.csv",
    ]
    assert clash.exists()  # never overwrites
    assert rows(history_dir / "pokemon" / clash.name) == [["draw", "pokemon", "drawn_at"]]


def test_old_bible_runs_become_the_english_game(history_dir):
    bible = history_dir / "bible"
    bible.mkdir(parents=True)
    (bible / "run_005_2026-12-04_10-00-00.csv").write_text("draw,person,drawn_at\n")
    (bible / "en").mkdir()
    (bible / "en" / "run_001_2026-12-01_10-00-00.csv").write_text("kept")
    (bible / "run_001_2026-12-01_10-00-00.csv").write_text("clash")  # same name as one in en/
    moved = migrate_history(history_dir)
    assert [p.relative_to(history_dir).as_posix() for p in moved] == [
        "bible/en/run_005_2026-12-04_10-00-00.csv"
    ]
    assert (bible / "en" / "run_001_2026-12-01_10-00-00.csv").read_text() == "kept"
    assert (bible / "run_001_2026-12-01_10-00-00.csv").exists()  # never overwritten
    assert migrate_history(history_dir) == []  # nothing more to do on the next start


def test_migration_is_a_no_op_when_there_is_nothing_to_move(history_dir):
    assert move_run_files(history_dir, history_dir / "pokemon") == []
    history_dir.mkdir()
    assert move_run_files(history_dir, history_dir / "pokemon") == []
    assert run_files(history_dir) == []
