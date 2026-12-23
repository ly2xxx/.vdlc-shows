"""Reports and warnings, as GitHub reads them."""
import pytest

from vdlc_shows.report import Report, output, say, warning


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


def test_say_prints_and_adds_a_line(tmp_path, monkeypatch, capsys):
    say("only here")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    say("## 你好")
    say("- a line")
    assert capsys.readouterr().out == "only here\n## 你好\n- a line\n" and (tmp_path / "summary.md").read_text(encoding="utf-8") == "## 你好\n- a line\n"


def test_an_output_may_have_several_lines_and_cannot_add_another(tmp_path, monkeypatch, capsys):
    output("name", "no workflow, no file")
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "output.txt"))
    output("problem", "first\nstories=99\nend\nEOF")
    output("stories", 0)
    first, *middle, last, second, zero, end = (tmp_path / "output.txt").read_text(encoding="utf-8").splitlines()
    assert first == f"problem<<{last}" and middle == ["first", "stories=99", "end", "EOF"] and len(last) > 30
    assert second == f"stories<<{end}" and zero == "0" and end != last and capsys.readouterr().out == ""
