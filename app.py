"""Run the Pokémon bingo draw app locally: `python app.py`."""

import csv
import sys

from bingo import create_app
from bingo.catalogue import CatalogueError
from bingo.game import RunFileError


def main():
    try:
        app = create_app()
    except (CatalogueError, RunFileError, OSError, UnicodeDecodeError, csv.Error) as exc:
        sys.exit(f"Cannot start: {exc}")
    app.run(host="127.0.0.1", port=5000)


if __name__ == "__main__":
    main()
