"""The check command: every problem is a row, and none is a traceback."""
import pytest

from vdlc_shows.__main__ import main


@pytest.fixture
def check(folder, capsys):
    def run():
        code = main(["check", "--show", str(folder)])
        return code, capsys.readouterr().out
    return run


def test_check_valid_fixture_rows(check):
    code, out = check()
    assert code == 0 and "## Check of Test Night" in out and "fail" not in out
    assert all(f"| ok | {name} |" in out for name in ("show.toml", "sources.py", "prompts.py", "checks.py", "stage.py"))
    assert "| warn | Ollama key |" in out and "| skip | mail settings |" in out


def test_check_does_not_print_secrets(check, monkeypatch):
    for name in ("OLLAMA_API_KEY", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO"):
        monkeypatch.setenv(name, "hidden-word")
    code, out = check()
    assert code == 0 and "| ok | Ollama key |" in out and "| ok | mail settings |" in out and "hidden-word" not in out


def test_check_missing_module_fails(check, folder):
    (folder / "sources.py").unlink()
    code, out = check()
    assert code == 1 and "| fail | sources.py | sources.py is missing |" in out and "| ok | stage.py |" in out


def test_check_sources_missing_names(check, folder):
    (folder / "sources.py").write_text("facts = 1\n", encoding="utf-8")
    code, out = check()
    assert code == 1 and "| fail | sources.py | has no items, facts |" in out


def test_check_stage_missing_names(check, folder):
    (folder / "stage.py").write_text("class Show:\n    def frame(self, t):\n        return None\n", encoding="utf-8")
    code, out = check()
    assert code == 1 and "| fail | stage.py | has no host_sheet, Show.stills |" in out


@pytest.mark.parametrize("content, said", [('raise RuntimeError("boom")', "RuntimeError: boom"), ('raise SystemExit("stop | here")', "SystemExit: stop \\| here"), ("def broken(:", "SyntaxError: ")])
def test_check_import_error_row_no_traceback(check, folder, content, said):
    (folder / "prompts.py").write_text(content + "\n", encoding="utf-8")
    code, out = check()
    assert code == 1 and f"| fail | prompts.py | can't be imported: {said}" in out and "Traceback" not in out


def test_check_exit_codes(check, folder):
    assert check()[0] == 0
    (folder / "show.toml").unlink()
    code, out = check()
    assert code == 1 and "| fail | show.toml | show.toml is missing |" in out


@pytest.mark.parametrize("error", [OSError("disk"), ValueError("bad")])
def test_main_catches_oserror_and_valueerror(folder, monkeypatch, capsys, error):
    def run(folder):
        raise error
    monkeypatch.setattr("vdlc_shows.check.run", run)
    assert main(["check", "--show", str(folder)]) == 2 and capsys.readouterr().err == f"error: {error}\n"


def test_check_bad_show_toml_replaces_module_rows(check, folder):
    (folder / "show.toml").write_text('name = ""\n', encoding="utf-8")
    code, out = check()
    assert code == 1 and "| fail | show.toml | name must be text that isn't empty |" in out and "| fail | show.toml | voices is missing |" in out and "stage.py" not in out


def test_the_check_reaches_the_summary(check, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    _, out = check()
    assert (tmp_path / "summary.md").read_text(encoding="utf-8") == out
