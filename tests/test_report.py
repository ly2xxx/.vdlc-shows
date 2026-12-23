"""Reports and warnings, as GitHub reads them."""
import pytest

from vdlc_shows.report import Report, warning


def test_markdown_escapes_cells():
    report = Report("Check of Test Night")
    report.add("ok", "show.toml")
    report.add("warn", "a|b", "two\nlines")
    assert report.markdown() == ("## Check of Test Night\n\n| Status | Item | Note |\n| :-- | :-- | :-- |\n| ok | show.toml |  |\n| warn | a\\|b | two lines |\n")


def test_failed():
    report = Report("x")
    for status in ("ok", "warn", "skip"):
        report.add(status, "item")
    assert not report.failed
    report.add("fail", "item")
    assert report.failed


def test_add_rejects_unknown_status():
    report = Report("x")
    with pytest.raises(ValueError, match="bad"):
        report.add("bad", "item")
    assert report.rows == []


def test_emit_prints_and_appends_summary(tmp_path, monkeypatch, capsys):
    report = Report("x")
    summary = tmp_path / "summary.md"
    summary.write_text("before\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    report.emit()
    assert capsys.readouterr().out == report.markdown() and summary.read_text(encoding="utf-8") == "before\n" + report.markdown()


def test_emit_without_summary(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    report = Report("x")
    report.emit()
    assert capsys.readouterr().out == report.markdown() and list(tmp_path.iterdir()) == []


def test_a_warning_is_one_safe_line(capsys):
    warning("Test: Night, mail", "50%\nwrong")
    assert capsys.readouterr().out == "::warning title=Test%3A Night%2C mail::50%25 wrong\n"
