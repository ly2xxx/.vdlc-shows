from pathlib import Path

import pytest

from vdlc_shows.settings import SettingsError, load


def write_show(tmp_path: Path, under: str = "") -> Path:
    folder = tmp_path / "show"
    folder.mkdir()
    (folder / "show.toml").write_text(
        'name = "Test Night"\n'
        'host = "Pip"\n'
        'prefix = "test-night"\n'
        'languages = ["en"]\n'
        'seconds = [120, 185]\n'
        f"{under}\n"
        "[voices]\n"
        'en = "pip-en"\n',
        encoding="utf-8",
    )
    return folder


def test_a_show_without_under_has_no_under_lines(tmp_path: Path) -> None:
    show = load(write_show(tmp_path))
    assert show.under == ()


def test_an_empty_under_list_is_allowed(tmp_path: Path) -> None:
    show = load(write_show(tmp_path, "under = []"))
    assert show.under == ()


def test_under_lines_are_kept_in_order(tmp_path: Path) -> None:
    show = load(write_show(tmp_path, 'under = ["Subscribe", "Watch the other show"]'))
    assert show.under == ("Subscribe", "Watch the other show")


@pytest.mark.parametrize(
    "under",
    [
        'under = "Subscribe"',
        'under = ["Subscribe", ""]',
        'under = ["Subscribe", "   "]',
        'under = [1]',
    ],
)
def test_a_bad_under_list_names_under(tmp_path: Path, under: str) -> None:
    with pytest.raises(SettingsError) as caught:
        load(write_show(tmp_path, under))
    assert "under must be a list of texts that aren't empty" in caught.value.problems
