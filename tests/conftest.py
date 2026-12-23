import shutil
from pathlib import Path

import pytest

FIXTURE = Path(__file__).resolve().parent / "fixtures/show"
VARIABLES = ("OLLAMA_API_KEY", "OLLAMA_HOST", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO", "MAIL_SERVER", "MAIL_PORT",
             "TEST_NIGHT_MODEL", "TEST_NIGHT_VOICE", "TEST_NIGHT_VOICE_ZH", "VDLC_SHOWS_MODELS", "GITHUB_STEP_SUMMARY")


@pytest.fixture(autouse=True)
def _nothing_from_outside(monkeypatch):
    """No test sees a real key or mail setting, or writes to a real run's summary."""
    for name in VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def folder(tmp_path):
    """A copy of the invented show, to change."""
    return Path(shutil.copytree(FIXTURE, tmp_path / "show", ignore=shutil.ignore_patterns("__pycache__")))
