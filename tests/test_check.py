"""The check command: every problem is a row, and none is a traceback."""
import json

import pytest
from test_scripts import FACTS, valid
from vdlc_shows.__main__ import main


@pytest.fixture
def check(folder, capsys):
    def run(*args):
        code = main(["check", "--show", str(folder), *args])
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
    assert code == 1 and "| fail | sources.py | has no items, facts, arrange, mark |" in out


def test_check_reads_the_values_of_prompts_and_checks(check, folder):
    (folder / "checks.py").write_text("CARDS = {}\nHOOK = None\nproblems = 1\n", encoding="utf-8")
    (folder / "prompts.py").write_text("def topics(items):\n    pass\n", encoding="utf-8")
    code, out = check()
    assert code == 1 and "| fail | checks.py | has no HOOK, problems |" in out and "| fail | prompts.py | has no INTRO, script |" in out


def test_check_stage_missing_names(check, folder):
    (folder / "stage.py").write_text("class Show:\n    def frame(self, t):\n        return None\n", encoding="utf-8")
    code, out = check()
    assert code == 1 and "| fail | stage.py | has no host_sheet, Show.stills |" in out


@pytest.mark.parametrize("content, said", [('raise RuntimeError("boom")', "RuntimeError: boom"), ('raise SystemExit("stop | here")', "SystemExit: stop \\| here"), ("def broken(:", "SyntaxError: ")])
def test_check_import_error_row_no_traceback(check, folder, content, said):
    (folder / "prompts.py").write_text(content + "\n", encoding="utf-8")
    code, out = check()
    assert code == 1 and f"| fail | prompts.py | can't be imported: {said}" in out and "Traceback" not in out


@pytest.fixture
def episode(tmp_path):
    folder = tmp_path / "2026-12-22-chair"
    folder.mkdir()

    def write(script, facts=FACTS):
        (folder / "facts.json").write_text(json.dumps(facts), encoding="utf-8")
        (folder / "script.json").write_text(script if isinstance(script, str) else json.dumps(script), encoding="utf-8")
        return "--episode", str(folder)
    return write


def test_check_reads_an_episode_that_a_person_changed(check, episode):
    code, out = check(*episode(valid()))
    assert code == 0 and "| ok | 2026-12-22-chair | about 2:" in out and "names to read: Supplied" in out
    code, out = check(*episode(valid() | {"logline": "All 99 of them."}))
    assert code == 1 and "| fail | 2026-12-22-chair | logline: number 99 is not in the facts |" in out
    for broken in ("{", "[]"):
        assert check(*episode(broken))[0] == 1


def test_check_reads_an_episode_in_its_own_language(check, episode):
    code, out = check(*episode(valid("zh")))
    assert code == 0 and "斯特拉瓦 = Strava" in out


def test_check_exit_codes(check, folder):
    assert check()[0] == 0
    (folder / "show.toml").unlink()
    code, out = check()
    assert code == 1 and "| fail | show.toml | show.toml is missing |" in out


@pytest.mark.parametrize("error", [OSError("disk"), ValueError("bad")])
def test_main_catches_oserror_and_valueerror(folder, monkeypatch, capsys, error):
    def run(folder, episode):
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
