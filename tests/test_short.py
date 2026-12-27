"""The best parts of a set: how they are asked for, checked, chosen without the model, and filmed."""
from __future__ import annotations

import json
import re

import numpy as np
import pytest
from test_film import _one_applause as _one_applause, ffmpeg as ffmpeg, level, recorded as recorded
from vdlc_shows import film, llm, settings, sfx, short, timing, trace
from vdlc_shows.record import Notes
from vdlc_shows.__main__ import main

PARTS = [("One", [(10, ""), (10, "audience laughs")]), ("Two", [(5, ""), (5, "big laugh"), (4, "audience laughs")]), ("Three", [(20, ""), (30, "big laugh")]),
         ("Four", [(6, "rimshot"), (4, "")]), ("Five", [(3, ""), (3, "applause")])]


def a_set(**more):
    """Five parts; each line's length is that of a recording."""
    return {"lang": "en", "title": "The Kettle", "logline": "A kettle talks back.", "end_card": ["Would you answer it?", "Comment: yes or no"], "segments": [
        {"name": name, "hook": f"Hook {name}", "card": {"type": "title"}, "lines": [{"text": f"{name} {n}.", "mood": "happy", "speech": float(seconds)} | ({"beat": beat} if beat else {})
                                                                                    for n, (seconds, beat) in enumerate(lines, 1)]} for name, lines in PARTS]} | more


def clip(part, first, last):
    return {"part": part, "from": first, "to": last}


@pytest.fixture
def show(folder):
    toml = folder / "show.toml"
    toml.write_text("short = 45\n" + toml.read_text(encoding="utf-8"), encoding="utf-8")
    return settings.load(folder)


@pytest.fixture
def model(monkeypatch):
    """Answers in turn; gives what it was asked."""
    monkeypatch.setenv("OLLAMA_API_KEY", "a key")
    monkeypatch.setattr(short, "WAIT", 0)

    def use(*answers):
        asked, left = [], list(answers)

        def chat(prompt, name):
            asked.append(prompt)
            answer = left.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return answer
        monkeypatch.setattr(llm, "chat_json", chat)
        return asked
    return use


@pytest.fixture
def whole(recorded):
    """The small recorded set, with all that a real script has."""
    file = recorded / "script.json"
    script = json.loads(file.read_text(encoding="utf-8"))
    for segment in script["segments"]:
        segment |= {"hook": f"Hook {segment['name']}", "card": {"type": "title"}}
    file.write_text(json.dumps(script | {key: a_set()[key] for key in ("title", "logline", "end_card")}), encoding="utf-8")
    return recorded


def names(script):
    return [segment["name"] for segment in script["segments"]]


def test_the_setting(folder):
    toml = folder / "show.toml"
    before = toml.read_text(encoding="utf-8")
    assert settings.load(folder).short == 0 and not short.wanted(settings.load(folder), a_set())
    for wrong in ("true", '"45"', "14", "181", "4.5"):
        toml.write_text(f"short = {wrong}\n" + before, encoding="utf-8")
        with pytest.raises(settings.SettingsError, match="short must be a whole number of seconds from 15 to 180"):
            settings.load(folder)


def test_only_an_english_set_has_one(show):
    assert short.wanted(show, a_set()) and short.wanted(show, {"segments": []}) and not short.wanted(show, a_set(lang="zh"))


@pytest.mark.parametrize("wrong, said", [
    ({"part": 1}, "whole numbers"), ("1", "whole numbers"), ({"part": True, "from": 1, "to": 2}, "whole numbers"), (clip(6, 1, 1), "no such lines"), (clip(0, 1, 1), "no such lines"), (clip(1, 0, 2), "no such lines"),
    (clip(1, 2, 1), "no such lines"), (clip(1, 1, 3), "no such lines"), (clip(1, 1, 1), "doesn't end on a line with a laugh"), (clip(4, 1, 1), "doesn't end on"), (clip(3, 1, 2), "it takes 53 seconds, and 42 is the most")])
def test_what_is_no_clip(show, wrong, said):
    assert said in short.problem(show, a_set(), wrong) and short.problem(show, a_set(), clip(2, 1, 2)) == ""


def test_the_question_shows_the_whole_set(show):
    text = short.prompt(show, a_set())
    assert "at most 45 seconds" in text and "the whole time: The Kettle\n" in text and "\nPart 2 (on the screen: Hook Two)\n  1. Two 1. (5 s)\n  2. Two 2. (5 s, big laugh)\n" in text
    assert text.count("\nPart ") == 5 and '{"clips": [{"part": 4,' in text


def test_the_models_ranking_is_kept_without_what_is_no_clip(show, model):
    asked = model({"clips": [{"part": 2, "to": 3, "needs": "nothing", "why": "x"}, {"part": 3, "to": 2}, {"part": 2, "to": 2}, {"part": 1, "to": 2}, "?", {"to": 2}]})
    assert short.choose(show, a_set()) == ([clip(2, 1, 3), clip(1, 1, 2)], "ranked by the model") and len(asked) == 1


@pytest.fixture
def noted(show, tmp_path, monkeypatch):
    """The spans that choosing the clips of a set leaves in the notes, without the command's own; the model gives these answers."""
    def run(*answers):
        left = iter(answers)
        monkeypatch.setenv("RUN_NOTES", str(tmp_path / "notes"))
        monkeypatch.setenv("OLLAMA_API_KEY", "key-word")
        monkeypatch.setattr(short, "WAIT", 0)
        monkeypatch.setattr(llm, "_send", lambda prompt, name, timeout: {"message": {"content": json.dumps(next(left))}})
        with trace.stage("write"):
            short.choose(show, a_set())
        return Notes.model_validate_json((tmp_path / "notes/2-write.json").read_text(encoding="utf-8")).spans[1:]
    return run


def test_the_model_call_and_clips_are_recorded(noted):
    choose, call = noted({"clips": [{"part": 2, "to": 3, "needs": "nothing", "why": "the best\ntwist"}, {"part": 1, "to": 2}]})
    assert choose.name == "Choose the Short's clips" and choose.attributes == {"how": "ranked by the model", "clips": ["part 2, lines 1 to 3: the best twist", "part 1, lines 1 to 2"]}
    assert (call.name, call.parent_id) == ("Ask the model", choose.span_id) and "twist" in str(call.call.answer) and len(call.call.prompt) == call.call.prompt_letters > 100


def test_fits_the_short_rule_is_recorded_for_a_refused_clip(noted):
    choose, _ = noted({"clips": [{"part": 3, "to": 2}, {"part": 1, "to": 2}, "?"]})
    assert [(rule.name, rule.passed, rule.found) for rule in choose.rules] == [("fits the Short", False, '{"part": 3, "from": 1, "to": 2}'), ("fits the Short", False, '"?"')]
    assert choose.rules[0].needed == "lines of one part that end on a laugh, in 42 seconds at most" and choose.rules[0].problems == ["part 3, lines 1 to 2: it takes 53 seconds, and 42 is the most"]


def test_a_clip_always_has_its_set_up(show, model):
    """The first real Short began with "That wait was my food app" and "At my aunt's house", without what had happened."""
    model({"clips": [clip(2, 3, 3), clip(1, 2, 2)]})
    assert short.choose(show, a_set())[0] == [clip(2, 1, 3), clip(1, 1, 2)]


def test_a_joke_that_needs_another_part_goes_to_the_end(show, model):
    model({"clips": [{"part": 5, "to": 2, "needs": "the kettle's name, from part 2"}, {"part": 1, "to": 2, "needs": "Nothing."}, {"part": 2, "to": 2, "needs": None}]})
    assert short.choose(show, a_set())[0] == [clip(1, 1, 2), clip(2, 1, 2), clip(5, 1, 2)]
    model({"clips": [{"part": 5, "to": 2, "needs": "part 2"}]})
    assert short.choose(show, a_set()) == ([clip(5, 1, 2)], "ranked by the model")   # better than none


@pytest.mark.parametrize("answers, why", [([{"clips": []}, []], "the model gave none"), ([{"clips": [clip(9, 1, 1)]}] * 2, "part 9, lines 1 to 1: there are no such lines"), ([OSError("x"), TimeoutError()], r"did not answer \(TimeoutError\)")])
def test_without_the_model_a_rule_chooses(show, model, answers, why):
    asked = model(*answers)
    clips, how = short.choose(show, a_set())
    assert clips == [clip(2, 1, 2), clip(1, 1, 2), clip(5, 1, 2)] and len(asked) == 2   # the loudest, then the quickest; the goodbye last; part 3 is too long, part 4 has no laugh
    assert re.search(f"^by the fixed rule, because .*{why}", how)


def test_without_a_key_it_does_not_ask_again(show, model, monkeypatch):
    asked = model(llm.LlmError("OLLAMA_API_KEY is not set"))
    monkeypatch.delenv("OLLAMA_API_KEY")
    assert short.choose(show, a_set())[0] and len(asked) == 1


def test_the_best_parts_that_fit_play_the_best_first(show):
    ranked = [clip(5, 1, 2), clip(1, 1, 2), clip(2, 1, 3)]   # 8.9, 22.3 and 18.9 seconds
    best = short.cut(show, a_set(short=ranked))
    assert names(best) == ["Five", "One"] and short.length(best) == pytest.approx(0.35 + 8.9 + 0.4 + 22.3 + 3) and best["title"] == "The Kettle"
    longer = a_set(short=[clip(2, 1, 3), clip(1, 1, 2), clip(5, 1, 2)])
    longer["segments"][0]["lines"][0]["speech"] = 14.0
    assert names(short.cut(show, longer)) == ["Two", "Five"]   # what doesn't fit makes room for the next
    longer["short"].pop()
    assert names(short.cut(show, longer)) == ["Two", "Five"]   # and the rule fills up what is left
    assert [line["text"] for line in short.cut(show, a_set(short=[clip(2, 2, 2), clip(1, 2, 2)]))["segments"][0]["lines"]] == ["Two 2."]


def test_a_set_from_before_or_with_a_wrong_list_still_has_one(show):
    assert names(short.cut(show, a_set())) == names(short.cut(show, a_set(short="?"))) == names(short.cut(show, a_set(short=[clip(9, 1, 1), 7]))) == ["Two", "One"]


def test_it_is_never_longer_than_the_setting(show):
    for first in range(1, 6):
        for last in range(1, 4):
            assert short.length(short.cut(show, a_set(short=[clip(first, 1, last), clip(2, 1, 3), clip(1, 1, 2)]))) <= 45


def test_a_set_without_a_laugh_has_none(show):
    quiet = a_set()
    for segment in quiet["segments"]:
        for line in segment["lines"]:
            line.pop("beat", None)
    with pytest.raises(ValueError, match="no part of the set ends on a laugh within 45 seconds"):
        short.cut(show, quiet)


def test_a_wrong_clip_by_hand_is_named(folder, show, capsys, monkeypatch):
    from test_check import FACTS
    from test_scripts import valid
    where = folder / "episodes/2026-12-22-kettle"
    where.mkdir(parents=True)
    (where / "facts.json").write_text(json.dumps(FACTS), encoding="utf-8")
    (where / "script.json").write_text(json.dumps(valid() | {"short": [clip(1, 1, 9)]}), encoding="utf-8")
    assert main(["check", "--show", str(folder), "--episode", str(where)]) == 1 and "the Short's part 1, lines 1 to 9: there are no such lines" in capsys.readouterr().out


def test_a_show_with_shorts_needs_an_upright_stage(folder, show, capsys):
    stage = folder / "stage.py"
    stage.write_text(stage.read_text(encoding="utf-8").replace("class Short(tall.Short)", "class Upright(tall.Short)"), encoding="utf-8")
    assert main(["check", "--show", str(folder)]) == 1 and "has no Short.frame" in capsys.readouterr().out


def test_it_is_filmed_beside_the_video(folder, show, whole, ffmpeg, capsys):
    asked = ffmpeg()
    assert main(["short", "--show", str(folder), "--episode", str(whole)]) == 0
    out = whole / "test-night-2026-12-22-kettle-short.mp4"
    said = capsys.readouterr().out
    assert said.startswith(f"**{out.name}**: 0:") and "He said “no.” I left." in said and [each.name for each in whole.glob("*.mp4")] == [out.name]
    script = json.loads((whole / "script.json").read_text(encoding="utf-8"))
    timing.apply_timing(whole, script)
    best = short.cut(show, script)
    assert out.stat().st_size == 1080 * 1920 * 3 * round(short.length(best) * timing.FPS) and "-s 1080x1920 -r 24" in asked.read_text()


def test_he_talks_at_once_and_stays(whole, show):
    script = json.loads((whole / "script.json").read_text(encoding="utf-8"))
    timing.apply_timing(whole, script)
    sound, is_open = film.mix(whole, short.cut(show, script), short.EDGES)
    full, _ = film.mix(whole, script)
    assert level(sound, 0.1) < 0.7 * level(full, 0.4) and any(is_open[:24]) and not any(is_open[-60:]) and level(sound, len(sound) / sfx.RATE - 2.5) > 0.03
    assert np.abs(sound).max() < 0.71


@pytest.mark.parametrize("change, said", [(lambda folder, toml, before: None, ""), (lambda folder, toml, before: toml.write_text(before.replace("short = 45\n", ""), encoding="utf-8"), "show.toml has no short")])
def test_a_show_without_the_setting_films_none(folder, show, whole, ffmpeg, capsys, change, said):
    ffmpeg()
    toml = folder / "show.toml"
    change(folder, toml, toml.read_text(encoding="utf-8"))
    assert main(["short", "--show", str(folder), "--episode", str(whole)]) == (2 if said else 0) and said in capsys.readouterr().err
