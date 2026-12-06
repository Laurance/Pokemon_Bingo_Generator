"""Game state backed by one CSV per game ("run") in the history folder.

The current game is the run file with the highest run number. Each draw is
appended to it immediately, so a refresh or restart resumes by re-reading it.
"""

import csv
import re
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

RUN_FILE_RE = re.compile(r"^run_(\d+)_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}\.csv$")


def header(column):
    """History CSV header; `column` names what was drawn ("pokemon", "number" or "person")."""
    return ["draw", column, "drawn_at"]


class GameCompleteError(Exception):
    """Everything has been drawn; only a reset can continue."""


class RunFileError(Exception):
    """The current run file cannot be read back as a valid game."""


@dataclass(frozen=True)
class Draw:
    number: int
    item: object  # catalogue.Item
    drawn_at: str


@dataclass(frozen=True)
class GameState:
    run_number: int
    run_file: str
    draws: tuple
    remaining: int
    total: int

    @property
    def complete(self):
        return self.remaining == 0


class GameStore:
    def __init__(self, catalogue, history_dir, clock=datetime.now, *, column="pokemon"):
        self._catalogue = catalogue
        self._header = header(column)
        self._history_dir = Path(history_dir)
        self._clock = clock
        self._lock = threading.Lock()
        self._history_dir.mkdir(parents=True, exist_ok=True)

        latest = self._latest_run()
        if latest is None:
            self._start_run(1)
        else:
            self._run_number, self._path = latest
            self._draws = self._load(self._path)

    def state(self):
        with self._lock:
            return self._state()

    def draw(self):
        with self._lock:
            drawn = {d.item.name for d in self._draws}
            remaining = [item for item in self._catalogue if item.name not in drawn]
            if not remaining:
                raise GameCompleteError("Everything has been drawn; reset to play again.")
            draw = Draw(
                number=len(self._draws) + 1,
                item=secrets.choice(remaining),
                drawn_at=self._clock().isoformat(timespec="seconds"),
            )
            with self._path.open("a", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow([draw.number, draw.item.name, draw.drawn_at])
            self._draws.append(draw)
            return draw, self._state()

    def reset(self):
        """Start the next game. A game with nothing drawn yet is kept as it is."""
        with self._lock:
            if self._draws:
                self._start_run(self._run_number + 1)
            return self._state()

    def _state(self):
        return GameState(
            run_number=self._run_number,
            run_file=self._path.name,
            draws=tuple(self._draws),
            remaining=len(self._catalogue) - len(self._draws),
            total=len(self._catalogue),
        )

    def _start_run(self, run_number):
        started = self._clock().strftime("%Y-%m-%d_%H-%M-%S")
        path = self._history_dir / f"run_{run_number:03d}_{started}.csv"
        with path.open("x", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerow(self._header)
        self._run_number, self._path, self._draws = run_number, path, []

    def _latest_run(self):
        runs = []
        for path in self._history_dir.iterdir():
            match = RUN_FILE_RE.match(path.name)
            if match and path.is_file():
                runs.append((int(match.group(1)), path))
        return max(runs, default=None)

    def _load(self, path):
        with path.open(newline="", encoding="utf-8-sig") as fh:
            rows = [row for row in csv.reader(fh) if any(cell.strip() for cell in row)]
        if not rows or [cell.strip() for cell in rows[0]] != self._header:
            raise RunFileError(f"{path.name}: expected header {','.join(self._header)}")

        draws, seen = [], set()
        for expected, row in enumerate(rows[1:], start=1):
            if len(row) != len(self._header):
                raise RunFileError(
                    f"{path.name} draw {expected}: expected {len(self._header)} columns"
                )
            number, name, drawn_at = (cell.strip() for cell in row)
            if number != str(expected):
                raise RunFileError(f"{path.name}: draw {number!r} out of order, expected {expected}")
            if name not in self._catalogue:
                raise RunFileError(f"{path.name} draw {expected}: {name!r} is not in the catalogue")
            if name in seen:
                raise RunFileError(f"{path.name} draw {expected}: {name!r} drawn twice")
            seen.add(name)
            draws.append(Draw(number=expected, item=self._catalogue.get(name), drawn_at=drawn_at))
        return draws


def move_run_files(source, target):
    """Move run files from the top of `source` into `target`; return the moved paths.

    Each one is moved unless a file with the same name is already there; nothing is ever
    overwritten, and other files (PDFs, videos, subfolders) are left alone. Running it again
    after a partial move finishes the job.
    """
    source, target = Path(source), Path(target)
    if not source.is_dir():
        return []
    moved = []
    for path in sorted(source.iterdir()):
        if not (path.is_file() and RUN_FILE_RE.match(path.name)):
            continue
        destination = target / path.name
        if destination.exists():
            continue
        target.mkdir(parents=True, exist_ok=True)
        path.rename(destination)
        moved.append(destination)
    return moved


def migrate_history(history_dir):
    """Bring older history layouts up to date; must run before any GameStore is created.

    - Pokémon games from before there were modes lived directly in history/: move them into
      history/pokemon/.
    - Bible games from before there were languages lived in history/bible/: they are the
      English game, so move them into history/bible/en/.
    """
    history_dir = Path(history_dir)
    return move_run_files(history_dir, history_dir / "pokemon") + move_run_files(
        history_dir / "bible", history_dir / "bible" / "en"
    )
