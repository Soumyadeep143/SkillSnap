import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))


@pytest.fixture(scope="session")
def app():
    from skillsnap import create_app

    application = create_app()
    application.config.update(TESTING=True)
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture(scope="session")
def pairs():
    import json

    from skillsnap import config

    return json.loads((config.FIXTURE_DIR / "pairs.json").read_text())["pairs"]
