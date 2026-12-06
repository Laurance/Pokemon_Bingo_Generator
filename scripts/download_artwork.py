"""Download official artwork for every Pokémon in pokemon.csv and add the image column.

Usage: python scripts/download_artwork.py [--csv images/pokemon/pokemon.csv] [--images images/pokemon]

Existing image files are kept, so hand-picked replacements survive re-runs.
The CSV is only rewritten once every Pokémon has an image.
"""

import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://pokeapi.co/api/v2"


class ArtworkError(Exception):
    pass


def fetch(url):
    """Return the body at `url`. The only network access in this script."""
    request = urllib.request.Request(url, headers={"User-Agent": "pokemon-bingo-draw/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def artwork_url(name):
    # Species lookup handles forms such as Aegislash, whose /pokemon/<name> entry doesn't exist.
    try:
        species = json.loads(fetch(f"{API}/pokemon-species/{name.lower()}"))
        default = next(v for v in species["varieties"] if v["is_default"])
        pokemon = json.loads(fetch(default["pokemon"]["url"]))
        url = pokemon["sprites"]["other"]["official-artwork"]["front_default"]
    except (OSError, KeyError, StopIteration, ValueError) as exc:
        raise ArtworkError(f"Could not find artwork for {name}: {exc}") from exc
    if not url:
        raise ArtworkError(f"PokeAPI has no official artwork for {name}")
    return url


def read_rows(csv_path):
    """Return (name, image) pairs; image is "" when the CSV has no image column yet."""
    with csv_path.open(newline="", encoding="utf-8-sig") as fh:
        rows = [[cell.strip() for cell in row] for row in csv.reader(fh) if row and row[0].strip()]
    return [(row[0], row[1] if len(row) > 1 else "") for row in rows[1:]]  # skip header


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", type=Path, default=ROOT / "images" / "pokemon" / "pokemon.csv")
    parser.add_argument("--images", type=Path, default=ROOT / "images" / "pokemon")
    args = parser.parse_args(argv)

    args.images.mkdir(parents=True, exist_ok=True)
    rows = []
    try:
        for name, image in read_rows(args.csv):
            if image and (args.csv.parent / image).is_file():
                print(f"  kept       {image}")
                rows.append([name, image])
                continue
            target = args.images / f"{name.lower()}.png"
            if target.exists():
                print(f"  kept       {target.name}")
            else:
                target.write_bytes(fetch(artwork_url(name)))
                print(f"  downloaded {target.name}")
            rows.append([name, Path(os.path.relpath(target, args.csv.parent)).as_posix()])
    except (ArtworkError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    with args.csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["name", "image"])
        writer.writerows(rows)
    print(f"Wrote {len(rows)} Pokémon to {args.csv.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
