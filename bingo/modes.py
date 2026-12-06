"""The bingo modes (Pokémon, Bible in three languages, Classic) and how each one's catalogue is
obtained.

Every part of the app that needs to know about modes (the Flask app, the routes,
the card generator and the standalone build) reads this registry.
"""

import logging
from dataclasses import dataclass
from pathlib import Path

from .catalogue import Catalogue, CatalogueError, CatalogueNotFoundError, Item, load_catalogue

log = logging.getLogger(__name__)

CLASSIC_COLUMNS = (("B", 1), ("I", 16), ("N", 31), ("G", 46), ("O", 61))  # letter, first number


class UnknownModeError(LookupError):
    """No mode has this id."""


@dataclass(frozen=True)
class Mode:
    id: str
    title: str  # shown to people, e.g. "Pokémon"
    history_column: str  # middle column of the history CSV: draw,<history_column>,drawn_at
    storage_key: str  # browser storage key used by the standalone page
    csv_path: str | None = None  # catalogue CSV, relative to the catalogue folder; None = generated
    required: bool = False  # a broken catalogue stops the app instead of disabling the mode
    columns: tuple | None = None  # (letter, first number) per card column, for numbered games
    family: str | None = None  # shared tile, logo and colours, e.g. "bible"; None = the id
    language: str | None = None  # shown to people, e.g. "Română"; None for single-language games
    name_column: str = "name"  # CSV column the names are read from
    history_path: str | None = None  # folder under history/; None = the id

    def __post_init__(self):
        if self.family is None:
            object.__setattr__(self, "family", self.id)
        if self.history_path is None:
            object.__setattr__(self, "history_path", self.id)

    @property
    def game_title(self):
        """Page and PDF title: "Pokémon Bingo", "Bible Bingo · Română"."""
        title = f"{self.title} Bingo"
        return f"{title} · {self.language}" if self.language else title

    @property
    def option_label(self):
        """Short label for menus: "Pokémon", "Bible · Română"."""
        return f"{self.title} · {self.language}" if self.language else self.title


BIBLE_CSV = "images/bible/bible.csv"

MODES = {
    mode.id: mode
    for mode in (
        Mode("pokemon", "Pokémon", "pokemon", "pokemon-bingo:v1", csv_path="images/pokemon/pokemon.csv",
             required=True),
        # The English game keeps the storage key it had before there were languages.
        Mode("bible-en", "Bible", "person", "bingo:bible:v1", csv_path=BIBLE_CSV,
             family="bible", language="English", history_path="bible/en"),
        Mode("bible-ro", "Bible", "person", "bingo:bible-ro:v1", csv_path=BIBLE_CSV,
             family="bible", language="Română", name_column="name_ro", history_path="bible/ro"),
        Mode("bible-es", "Bible", "person", "bingo:bible-es:v1", csv_path=BIBLE_CSV,
             family="bible", language="Español", name_column="name_es", history_path="bible/es"),
        Mode("classic", "Classic", "number", "bingo:classic:v1", columns=CLASSIC_COLUMNS),
    )
}

# Old ids that still work: links, bookmarks, open pages and build commands from before languages.
MODE_ALIASES = {"bible": "bible-en"}


def resolve_mode_id(mode_id):
    return MODE_ALIASES.get(mode_id, mode_id)


def get_mode(mode_id):
    try:
        return MODES[resolve_mode_id(mode_id)]
    except KeyError:
        raise UnknownModeError(f"Unknown mode {mode_id!r}; choose one of: {', '.join(MODES)}")


def classic_catalogue():
    """The 75 American bingo numbers: B 1-15, I 16-30, N 31-45, G 46-60, O 61-75."""
    return Catalogue(
        Item(name=f"{letter} {n}", column=letter)
        for letter, first in CLASSIC_COLUMNS
        for n in range(first, first + 15)
    )


def load_mode_catalogue(mode, catalogue_dir):
    """Return the mode's catalogue, or raise CatalogueError (including when its CSV is missing)."""
    if mode.csv_path is None:
        return classic_catalogue()
    return load_catalogue(Path(catalogue_dir) / mode.csv_path, mode.name_column)


@dataclass(frozen=True)
class ModeStatus:
    mode: Mode
    catalogue: Catalogue | None  # None when the mode can't be played
    reason: str | None = None  # why it can't be played; None means "coming soon" (no catalogue yet)

    @property
    def available(self):
        return self.catalogue is not None


def mode_status(mode, catalogue_dir):
    """Load one mode. Only a required mode's broken catalogue raises; others become unavailable."""
    try:
        return ModeStatus(mode, load_mode_catalogue(mode, catalogue_dir))
    except CatalogueError as exc:
        if mode.required:
            raise
        if isinstance(exc, CatalogueNotFoundError):
            return ModeStatus(mode, None)  # coming soon
        log.warning("%s is unavailable: %s", mode.game_title, exc)
        return ModeStatus(mode, None, reason=str(exc))


def load_modes(catalogue_dir):
    """Every mode's status, in home-page order."""
    return {mode.id: mode_status(mode, catalogue_dir) for mode in MODES.values()}
