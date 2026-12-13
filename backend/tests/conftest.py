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


@pytest.fixture(autouse=True)
def _reset_rate_limiters():
    """Empty the in-process counters before each test, so one test's requests
    cannot rate-limit another test."""
    from skillsnap import api as api_module

    api_module._analyze_limiter.reset()
    api_module._global_limiter.reset()
    yield
