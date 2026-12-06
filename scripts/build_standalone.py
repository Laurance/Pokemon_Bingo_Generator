"""Build one self-contained game page for a mode, playable without Python or a server.

Usage: python scripts/build_standalone.py --mode {pokemon,bible-en,bible-ro,bible-es,classic}
           [--catalogue-dir .] [--csv images/pokemon/pokemon.csv] [--out dist/bingo_<mode>.html]

Bible comes in English (bible-en, or plain "bible"), Romanian (bible-ro) and Spanish (bible-es);
each language is its own file and its own game.

Every image, stylesheet and script is embedded in the one file, so it can be
copied to any computer and opened by double-clicking. The game is remembered in
that browser's storage instead of history CSV files. The file holds only that
mode's game page: no home page and no card printing.
"""

import argparse
import base64
import os
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # allow `python scripts/build_standalone.py`
    sys.path.insert(0, str(ROOT))

from bingo.catalogue import CatalogueError, load_catalogue  # noqa: E402
from bingo.modes import (  # noqa: E402
    MODE_ALIASES,
    MODES,
    UnknownModeError,
    get_mode,
    mode_status,
    resolve_mode_id,
)

STATIC = ROOT / "static"
TEMPLATES = ROOT / "templates"
MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
}


class BuildError(Exception):
    pass


def data_uri(path):
    mime = MIME_TYPES.get(path.suffix.lower())
    if mime is None:
        raise BuildError(
            f"Unsupported image type for {path.name}; use one of: {', '.join(sorted(MIME_TYPES))}"
        )
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def inline_script(text):
    # A literal "</script" inside an inline script would end the tag early.
    return text.replace("</script", "<\\/script")


def inline_style(text):
    return text.replace("</style", "<\\/style")


def load_for_build(mode, catalogue_dir=ROOT, csv_path=None):
    """The mode's catalogue, or raise CatalogueError/BuildError explaining why it can't be built."""
    if csv_path is not None:
        if mode.csv_path is None:
            raise BuildError(f"{mode.game_title} has no catalogue file; leave out --csv")
        return load_catalogue(csv_path, mode.name_column)
    status = mode_status(mode, catalogue_dir)
    if not status.available:
        reason = status.reason or f"add {mode.csv_path} and its pictures first"
        raise BuildError(f"{mode.game_title} isn't available: {reason}")
    return status.catalogue


# The English Bible file keeps the name it had before languages: browsers may keep saved games
# per file, so a renamed file could lose the game in progress.
OUTPUT_NAMES = {"bible-en": "bingo_bible.html"}


def default_out(mode_id):
    mode_id = resolve_mode_id(mode_id)
    return ROOT / "dist" / OUTPUT_NAMES.get(mode_id, f"bingo_{mode_id}.html")


def render(mode_id, catalogue_dir=ROOT, csv_path=None):
    """Return the standalone page as a string, or raise CatalogueError/BuildError."""
    mode = get_mode(mode_id)
    catalogue = load_for_build(mode, catalogue_dir, csv_path)
    items = [
        {"name": item.name, "image": data_uri(item.image) if item.image else None}
        for item in catalogue
    ]

    def read(relative):
        return (STATIC / relative).read_text(encoding="utf-8")

    assets = {
        "bootstrap_css": inline_style(read("vendor/bootstrap/bootstrap.min.css")),
        "app_css": inline_style(read("css/app.css")),
        "bootstrap_js": inline_script(read("vendor/bootstrap/bootstrap.bundle.min.js")),
        "local_game_js": inline_script(read("js/local-game.js")),
        "app_js": inline_script(read("js/app.js")),
    }
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))
    return env.get_template("game.html").render(
        standalone=True,
        mode="standalone",
        game=mode,
        catalogue=items,
        state=None,
        api=None,
        assets=assets,
    )


def build(mode_id, out_path=None, catalogue_dir=ROOT, csv_path=None):
    html = render(mode_id, catalogue_dir, csv_path)  # fails before anything is written
    out_path = Path(out_path or default_out(mode_id))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    tmp.write_text(html, encoding="utf-8")
    os.replace(tmp, out_path)
    return out_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--mode", required=True, choices=[*MODES, *MODE_ALIASES], help="which game to build"
    )
    parser.add_argument(
        "--catalogue-dir", type=Path, default=ROOT, help="project folder holding images/<game>/<game>.csv"
    )
    parser.add_argument("--csv", type=Path, help="use this catalogue CSV instead")
    parser.add_argument("--out", type=Path, help="output HTML file (default dist/bingo_<mode>.html)")
    args = parser.parse_args(argv)
    try:
        out = build(args.mode, args.out, args.catalogue_dir, args.csv)
    except (CatalogueError, BuildError, UnknownModeError, OSError, UnicodeDecodeError) as exc:
        print(f"Cannot build: {exc}", file=sys.stderr)
        return 1
    size_mb = out.stat().st_size / 1_000_000
    print(f"Built {out} ({size_mb:.1f} MB). Send this one file; double-click it to play.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
