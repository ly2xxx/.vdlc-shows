"""A show's settings: what show.toml may hold, the variables, and the show's own files."""
import json
import shutil
import sys
from pathlib import Path

import pytest

from vdlc_shows import settings
from vdlc_shows.__main__ import main

GOOD = {"name": '"Test Night"', "host": '"Pip"', "prefix": '"test-night"', "languages": '["en", "zh"]', "seconds": "[120, 185]",
        "voices": '{en = "pip-en", zh = "pip-zh"}'}


def write(folder, **changes):
    lines = [f"{key} = {value}" for key, value in (GOOD | changes).items() if value is not None]
    (folder / "show.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def problems(folder):
    with pytest.raises(settings.SettingsError) as error:
        settings.load(folder)
    assert str(error.value) == "; ".join(error.value.problems)
    return error.value.problems


def test_load_valid_fixture_show(folder):
    show = settings.load(folder)
    assert (show.folder, show.name, show.host, show.prefix) == (folder.resolve(), "Test Night", "Pip", "test-night")
    assert show.languages == ("en", "zh") and show.seconds == (120, 185) and show.voices == {"en": "pip-en", "zh": "pip-zh"}
    assert show.model == "deepseek-v4.1-flash:cloud"


def test_default_model(folder):
    assert settings.load(write(folder)).model == settings.DEFAULT_MODEL == "deepseek-v4.1-flash:cloud"
    assert settings.load(write(folder, model='"other:cloud"')).model == "other:cloud"


def test_the_folder_may_be_relative(folder, monkeypatch):
    monkeypatch.chdir(folder.parent)
    assert settings.load("show").folder == folder.resolve()


def refuses(folder, said, *values, key=None):
    """Each of these values is one problem, which starts with `said`."""
    for value in values:
        found = problems(write(folder, **{key or said.split()[0]: value}))
        assert len(found) == 1 and found[0].startswith(said), (value, found)


def test_missing_required_key(folder):
    for key in GOOD:
        assert problems(write(folder, **{key: None})) == [f"{key} is missing"]


def test_unknown_key(folder):
    assert problems(write(folder, extra="1")) == ["extra is not a setting"]


def test_empty_text_fields(folder):
    refuses(folder, "name must be text", '""', '" "', "3")
    refuses(folder, "host must be text", '""', '"\\n"', "[]")
    refuses(folder, "model must be text", '""', '" "', "true")
    refuses(folder, "voices.zh must be text", '{en = "pip-en", zh = ""}', '{en = "pip-en", zh = 1}', key="voices")


def test_prefix_validation(folder):
    refuses(folder, "prefix must be", '"Test"', '"test night"', '"test--night"', '"-test"', '"test-"', '"1test"', '"test-night\\n"', '""', "1")
    for good in ("test", "test-night", "test2-9"):
        assert settings.load(write(folder, prefix=f'"{good}"')).prefix == good


def test_languages_validation_and_acceptance(folder):
    refuses(folder, "languages must be", "[]", '["en", "en"]', '["fr"]', '["en", "fr"]', '"en"', '[["en"]]', "1")
    voices = {"en": 'en = "a"', "zh": 'zh = "b"'}
    for good in (("en",), ("zh",), ("en", "zh"), ("zh", "en")):
        listed, table = ", ".join(f'"{item}"' for item in good), ", ".join(voices[item] for item in good)
        assert settings.load(write(folder, languages=f"[{listed}]", voices=f"{{{table}}}")).languages == good


def test_seconds_validation(folder):
    refuses(folder, "seconds must be", "[185, 120]", "[120, 120]", "[0, 120]", "[-1, 120]", "[120]", "[1, 2, 3]", "[120, 185.5]", "[true, 185]", '["1", "2"]', "180")


def test_missing_voice(folder):
    assert problems(write(folder, voices='{en = "pip-en"}')) == ["voices.zh is missing"]
    assert problems(write(folder, voices='"pip-en"')) == ["voices must be a table"]
    assert problems(write(folder, languages='["en"]')) == ["voices.zh is not one of the show's languages"]


def test_multiple_problems(folder):
    assert len(problems(write(folder, name=None, prefix='"NO"', seconds="[3, 2]", colour="1"))) == 4


@pytest.mark.parametrize("content", [None, b"name = ", b"name = '\xff'"])
def test_missing_and_unreadable_show_toml(folder, content):
    (folder / "show.toml").unlink()
    if content is not None:
        (folder / "show.toml").write_bytes(content)
    found = problems(folder)
    assert len(found) == 1 and found[0].startswith("show.toml is missing" if content is None else "show.toml can't be read: ")


def test_env_and_text_model(folder, monkeypatch):
    show = settings.load(folder)
    assert show.env("MODEL") == "" and show.env("MODEL", "x") == "x" and show.text_model == show.model
    monkeypatch.setenv("TEST_NIGHT_MODEL", " other:cloud\n")
    assert show.env("MODEL") == show.text_model == "other:cloud"
    monkeypatch.setenv("TEST_NIGHT_MODEL", " ")
    assert show.text_model == show.model


def test_voice(folder, monkeypatch):
    show = settings.load(folder)
    assert (show.voice("en"), show.voice("zh")) == ("pip-en", "pip-zh")
    monkeypatch.setenv("TEST_NIGHT_VOICE", "bm_daniel")
    monkeypatch.setenv("TEST_NIGHT_VOICE_ZH", "zf_xiaoxiao")
    assert (show.voice("en"), show.voice("zh")) == ("bm_daniel", "zf_xiaoxiao")


def test_module_imports_with_relative_import(folder):
    path, show = list(sys.path), settings.load(folder)
    stage = show.module("stage")
    assert stage.look.MARKER == "test-night-look" and callable(stage.host_sheet) and callable(stage.Show) and show.module("stage") is stage
    assert sys.path == path and "stage" not in sys.modules and "look" not in sys.modules


def test_module_not_shared_between_folders(folder, tmp_path):
    other = Path(shutil.copytree(folder, tmp_path / "other"))
    (other / "look.py").write_text("MARKER = 1\n", encoding="utf-8")
    first, second = settings.load(folder).module("stage"), settings.load(other).module("stage")
    assert first is not second and (first.look.MARKER, second.look.MARKER) == ("test-night-look", 1)


def test_missing_module(folder):
    (folder / "checks.py").unlink()
    with pytest.raises(settings.SettingsError, match="checks.py is missing"):
        settings.load(folder).module("checks")


def test_module_import_error_propagates(folder):
    (folder / "sources.py").write_text('raise RuntimeError("boom")\n', encoding="utf-8")
    with pytest.raises(RuntimeError, match="boom"):
        settings.load(folder).module("sources")


def test_min_words_is_optional_and_a_whole_number(folder):
    toml = folder / "show.toml"
    before = toml.read_text(encoding="utf-8")
    assert settings.load(folder).min_words == 0
    toml.write_text("min_words = 90\n" + before, encoding="utf-8")
    assert settings.load(folder).min_words == 90
    for wrong in ("-1", "true", '"90"', "1.5"):
        toml.write_text(f"min_words = {wrong}\n" + before, encoding="utf-8")
        with pytest.raises(settings.SettingsError, match="min_words must be a whole number"):
            settings.load(folder)


def test_the_words_a_voice_gets_wrong(folder):
    show = settings.load(folder)
    assert show.aloud == {"letters": ["EV"], "said": {"24/7": "24 7"}, "readings": {"点球": "dian3 qiu2"}}
    assert settings.load(write(folder)).aloud == {} and settings.load(write(folder, aloud="{capitals = []}")).aloud == {"capitals": []}


@pytest.mark.parametrize("value, said", [
    ("3", "aloud must be a table"), ("{loud = 1}", "aloud.loud is not a setting"), ('{letters = "EV"}', "aloud.letters must be a list of texts"), ('{letters = ["EV", ""]}', "aloud.letters must be a list of texts"),
    ("{capitals = {}}", "aloud.capitals must be a list of texts"), ('{said = ["a"]}', "aloud.said must be a table of texts"), ("{said = {EV = 1}}", "aloud.said must be a table of texts"),
    ('{readings = {"点球" = "dian3"}}', "aloud.readings.点球 must have one syllable with its tone for each character, such as dian3 qiu2"),
    ('{readings = {"点球" = "dian qiu"}}', "aloud.readings.点球 must have one syllable with its tone for each character, such as dian3 qiu2")])
def test_aloud_problems(folder, value, said):
    assert problems(write(folder, aloud=value)) == [said]


def test_what_the_script_book_says_about_the_show(folder):
    book = settings.load(folder).book
    assert book["en"] == {"intro": ["Pip is made up. {source}"], "notes": {"Who Pip is": "A kettle repairer who talks back."}, "words": {"hook": "HOOK: "}}
    assert book["zh"] == {"words": {"show": "测试之夜", "host": "皮普"}} and settings.load(write(folder)).book == {}
    assert settings.load(write(folder, book='{en = {words = {read = ""}}}')).book["en"]["words"] == {"read": ""}   # an empty word leaves its line out


@pytest.mark.parametrize("value, said", [
    ("3", "book must be a table"), ("{fr = {}}", "book.fr must be one of en, zh"), ("{en = 3}", "book.en must be a table"), ("{en = {loud = 1}}", "book.en.loud is not a setting"),
    ('{en = {intro = "a"}}', "book.en.intro must be a list of texts"), ('{en = {intro = ["a", ""]}}', "book.en.intro must be a list of texts"), ("{en = {notes = [1]}}", "book.en.notes must be a table of texts"),
    ("{zh = {notes = {a = 1}}}", "book.zh.notes must be a table of texts"), ("{en = {words = {hook = 1}}}", "book.en.words must be a table of texts"),
    ('{en = {words = {hock = "a"}}}', "book.en.words.hock is not one of the book's words"), ('{en = {intro = ["By {hosts}"]}}', "book.en.intro: {hosts} is not something the book can fill in"),
    ('{en = {words = {about = "{}"}}}', "book.en.words: {} is not something the book can fill in")])
def test_book_problems(folder, value, said):
    assert problems(write(folder, book=value)) == [said]


def test_the_words_of_a_language_the_show_leaves_out_may_stay(folder):
    show = settings.load(write(folder, languages='["en"]', voices='{en = "pip-en"}', book='{zh = {intro = ["a"]}}'))
    assert show.languages == ("en",) and show.book == {"zh": {"intro": ["a"]}}


def test_the_settings_command_gives_only_the_shows_own_variables(folder, monkeypatch, capsys):
    assert main(["settings", "--show", str(folder)]) == 0 and capsys.readouterr().out == "SHOW_NAME=Test Night\nSHOW_PREFIX=test-night\nSHOW_SHORT=0\n"
    monkeypatch.setenv("VARIABLES", json.dumps({"TEST_NIGHT_MODEL": "other:cloud", "TEST_NIGHT_LANGUAGE": " chinese\nPATH=/tmp ", "TEST_NIGHT_VOICE": "", "TEST_NIGHT_VOICE_ZH": "zf_xiaoxiao", "ANOTHER_MODEL": "x", "PATH": "/tmp"}))
    assert main(["settings", "--show", str(folder)]) == 0
    assert capsys.readouterr().out.splitlines()[3:] == ["TEST_NIGHT_MODEL=other:cloud", "TEST_NIGHT_LANGUAGE=chinese PATH=/tmp", "TEST_NIGHT_VOICE_ZH=zf_xiaoxiao"]


def test_a_commands_error_is_the_steps_problem(folder, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "output.txt"))
    assert main(["settings", "--show", str(tmp_path / "nothing")]) == 2
    assert capsys.readouterr().err == "error: show.toml is missing\n" and "\nshow.toml is missing\n" in (tmp_path / "output.txt").read_text(encoding="utf-8")


def test_hashtags_are_optional_single_words(folder):
    toml = folder / "show.toml"
    before = toml.read_text(encoding="utf-8")
    assert settings.load(folder).hashtags == ()
    toml.write_text('hashtags = ["Comedy", "StandUp"]\n' + before, encoding="utf-8")
    assert settings.load(folder).hashtags == ("Comedy", "StandUp")
    for wrong in ('"Comedy"', '["#Comedy"]', '["Stand up"]', '["2026"]', "[7]"):
        toml.write_text(f"hashtags = {wrong}\n" + before, encoding="utf-8")
        with pytest.raises(settings.SettingsError, match="hashtags must be a list of single words"):
            settings.load(folder)
