"""Bingo draw app: Pokémon, Bible (English, Romanian, Spanish) and Classic modes."""

import logging
from pathlib import Path

from flask import Flask

from .catalogue import CatalogueError
from .game import GameStore, RunFileError, migrate_history
from .modes import ModeStatus, load_modes

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent


def create_app(config=None):
    app = Flask(
        __name__,
        template_folder=str(ROOT / "templates"),
        static_folder=str(ROOT / "static"),
    )
    app.config.from_mapping(
        CATALOGUE_DIR=ROOT,  # the project root; each game's CSV sits in its images folder
        IMAGES_DIR=ROOT / "images",
        HISTORY_DIR=ROOT / "history",
    )
    if config:
        app.config.update(config)

    images_dir = Path(app.config["IMAGES_DIR"]).resolve()
    modes = load_modes(app.config["CATALOGUE_DIR"])
    for status in modes.values():
        for item in status.catalogue or ():
            if item.image is not None and not item.image.is_relative_to(images_dir):
                raise CatalogueError(f"Image for {item.name!r} must be inside {images_dir}")

    history_dir = Path(app.config["HISTORY_DIR"])
    migrate_history(history_dir)
    games = {}
    for mode_id, status in modes.items():
        if not status.available:
            continue
        try:
            games[mode_id] = GameStore(
                status.catalogue,
                history_dir / status.mode.history_path,
                column=status.mode.history_column,
            )
        except RunFileError as exc:
            if status.mode.required:
                raise
            # A bad history file for an optional game disables just that game.
            log.warning("%s is unavailable: %s", status.mode.game_title, exc)
            modes[mode_id] = ModeStatus(status.mode, None, reason=str(exc))

    app.config["IMAGES_DIR"] = images_dir
    app.extensions["bingo.modes"] = modes
    app.extensions["bingo.games"] = games

    from .routes import bp

    app.register_blueprint(bp)
    return app
