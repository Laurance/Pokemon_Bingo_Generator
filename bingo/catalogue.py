"""Catalogues of bingo items, and loading/validating a catalogue CSV (columns: name, image).

A CSV may hold names in several languages (e.g. name, name_ro, name_es); the caller picks the
column to read with `name_column`. Other columns are ignored.
"""

import csv
from dataclasses import dataclass
from pathlib import Path



class CatalogueError(Exception):
    """The catalogue CSV is missing, malformed, or points at missing images."""


class CatalogueNotFoundError(CatalogueError):
    """The catalogue CSV doesn't exist (yet)."""


@dataclass(frozen=True)
class Item:
    """One thing that can be drawn: a Pokémon, a person, or a Classic number like "B 12"."""

    name: str
    image: Path | None = None  # absolute path to the image file; None for text-only items
    column: str | None = None  # B/I/N/G/O for Classic numbers; None otherwise


class Catalogue:
    def __init__(self, items):
        self._items = tuple(items)
        self._by_name = {item.name: item for item in self._items}

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        return len(self._items)

    def __contains__(self, name):
        return name in self._by_name

    def get(self, name):
        return self._by_name[name]

    @property
    def names(self):
        return [item.name for item in self._items]


def load_catalogue(csv_path, name_column="name"):
    """Read names from `name_column` of `csv_path`; images resolve relative to the CSV's folder."""
    csv_path = Path(csv_path)
    if not csv_path.is_file():
        raise CatalogueNotFoundError(f"Catalogue file not found: {csv_path}")

    with csv_path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        header = [col.strip().lower() for col in next(reader, [])]
        missing = [col for col in (name_column, "image") if col not in header]
        if missing:
            raise CatalogueError(
                f"{csv_path.name}: header must include {name_column}, image; "
                f"missing {', '.join(missing)}"
            )
        name_idx, image_idx = header.index(name_column), header.index("image")

        items, seen = [], set()
        for row in reader:
            line = reader.line_num
            cells = [cell.strip() for cell in row]
            if not any(cells):
                continue
            name = cells[name_idx] if name_idx < len(cells) else ""
            image = cells[image_idx] if image_idx < len(cells) else ""
            if not name:
                raise CatalogueError(f"{csv_path.name} line {line}: empty {name_column}")
            if name in seen:
                raise CatalogueError(f"{csv_path.name} line {line}: duplicate name {name!r}")
            if not image:
                raise CatalogueError(f"{csv_path.name} line {line}: no image for {name!r}")
            image_path = (csv_path.parent / image).resolve()
            if not image_path.is_file():
                raise CatalogueError(
                    f"{csv_path.name} line {line}: image for {name!r} not found: {image}"
                )
            seen.add(name)
            items.append(Item(name=name, image=image_path))

    if not items:
        raise CatalogueError(f"{csv_path.name}: nothing listed")
    return Catalogue(items)
