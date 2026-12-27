import shutil
from pathlib import Path

import pytest
import reportlab

FIXTURE = Path(__file__).resolve().parent / "fixtures/show"
VARIABLES = ("OLLAMA_API_KEY", "OLLAMA_HOST", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO", "MAIL_SERVER", "MAIL_PORT", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_TOKEN", "TEST_NIGHT_YOUTUBE_CHANNEL",
             "TEST_NIGHT_MODEL", "TEST_NIGHT_LANGUAGE", "TEST_NIGHT_VOICE", "TEST_NIGHT_VOICE_ZH", "VDLC_SHOWS_MODELS", "GITHUB_STEP_SUMMARY", "GITHUB_OUTPUT", "VARIABLES", "REPO", "REF", "ISSUE", "RUN_URL", "PR", "RUN_NOTES")


@pytest.fixture(autouse=True)
def _nothing_from_outside(monkeypatch):
    """No test sees a real key or mail setting, or writes to a real run's summary."""
    for name in VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def folder(tmp_path):
    """A copy of the invented show, to change."""
    return Path(shutil.copytree(FIXTURE, tmp_path / "show", ignore=shutil.ignore_patterns("__pycache__")))


@pytest.fixture
def fonts(monkeypatch):
    """The books in the fonts inside reportlab, which every machine that runs these tests has."""
    from vdlc_shows import book
    files = tuple(str(Path(reportlab.__file__).parent / "fonts" / name) for name in ("Vera.ttf", "VeraBd.ttf"))
    monkeypatch.setattr(book, "FONTS", {"en": files, "zh": files})
