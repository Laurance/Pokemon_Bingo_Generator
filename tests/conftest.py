from datetime import datetime, timedelta

import pytest

from bingo import create_app
from bingo.catalogue import load_catalogue

NAMES = ["Pikachu", "Eevee", "Togepi", "Vulpix"]


@pytest.fixture
def catalogue_dir(tmp_path):
    """The project folder: each game's CSV sits in images/<game>/."""
    return tmp_path


@pytest.fixture
def catalogue_path(catalogue_dir):
    images = catalogue_dir / "images" / "pokemon"
    images.mkdir(parents=True)
    lines = ["name,image"]
    for name in NAMES:
        (images / f"{name.lower()}.png").write_bytes(b"\x89PNG fake")
        lines.append(f"{name},{name.lower()}.png")
    path = images / "pokemon.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def catalogue(catalogue_path):
    return load_catalogue(catalogue_path)


@pytest.fixture
def history_dir(tmp_path):
    return tmp_path / "history"


class FakeClock:
    """Starts at a fixed time and advances one second per call."""

    def __init__(self, start=datetime(2026, 10, 11, 15, 30, 0)):
        self.now = start

    def __call__(self):
        current = self.now
        self.now += timedelta(seconds=1)
        return current


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def app_config(catalogue_dir, catalogue_path, history_dir):
    return {
        "TESTING": True,
        "CATALOGUE_DIR": catalogue_dir,
        "IMAGES_DIR": catalogue_dir / "images",
        "HISTORY_DIR": history_dir,
    }


@pytest.fixture
def app(app_config):
    return create_app(app_config)


@pytest.fixture
def client(app):
    return app.test_client()
