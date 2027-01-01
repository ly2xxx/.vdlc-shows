"""Writing a picked story's scripts, with a replaced model."""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
from pathlib import Path

import pytest
from test_scripts import valid
from vdlc_shows import llm, settings, topics, write
from vdlc_shows.__main__ import main
from vdlc_shows.record import Notes

SOURCE = {"key": "test:1", "source": "Test Wire", "title": "A Kettle Learns to Whistle", "url": "https://example.com/1", "date": "2026-12-21"}
TOPIC = {"items": [1], "title": "A pitch with 99 in it", "why": "why", "angle": "angle", "hook": "hook", "joke": "joke", "sources": [SOURCE]}
PICKED = {"episode": "2026-12-22-kettle", "day": "2026-12-22", "number": 2, "languages": ["en", "zh"], "topic": TOPIC}


def english(**more):
    """A set that needs only what the fixture show's news says: the 7 whistles."""
    script = valid()
    for card in (segment["card"] for segment in script["segments"]):
        card.update({"big": "7"} if card["type"] == "stat" else {})
    return script | more


def chinese(adapted=True, **more):
    script = english() | valid("zh") | {"names": [{"en": "Kettle", "zh": "水壶"}]}
    for segment in script["segments"]:
        segment["card"].update({"big": "7"} if segment["card"]["type"] == "stat" else {})
    return script | ({"adaptation": [{"en": "a", "zh": "甲", "why": "c"}] * 5} if adapted else {}) | more


@pytest.fixture
def desk(folder, tmp_path, monkeypatch):
    """Runs `write` with the model's answers; gives the exit code, the prompts and what made.json says."""
    monkeypatch.setattr(write, "WAIT", 0)

    def use(*answers, picked=None, issue=None, **changes):
        prompts = []

        def chat(prompt, model):
            prompts.append(prompt)
            answer = answers[len(prompts) - 1]
            if isinstance(answer, Exception):
                raise answer
            return copy.deepcopy(answer)
        if os.environ.get("RUN_NOTES"):   # then through the real `chat_json`, which notes each question
            monkeypatch.setattr(llm, "_send", lambda prompt, model, timeout: {"message": {"content": json.dumps(chat(prompt, model))}})
        else:
            monkeypatch.setattr(llm, "chat_json", chat)
        (tmp_path / "topic.json").write_text(json.dumps(PICKED | changes if picked is None else picked), encoding="utf-8")
        made = tmp_path / "out/made.json"
        made.unlink(missing_ok=True)
        code = main(["write", "--show", str(folder), "--pick", str(tmp_path / "topic.json"), "--root", str(tmp_path / "episodes"), "--made", str(made), *(["--issue", str(issue)] if issue else [])])
        return code, prompts, json.loads(made.read_text(encoding="utf-8")) if made.exists() else None
    return use


def read(book, name):
    from pathlib import Path
    return json.loads((Path(book["folder"]) / f"{name}.json").read_text(encoding="utf-8"))


def folders(tmp_path):
    return sorted(path.name for path in (tmp_path / "episodes").iterdir()) if (tmp_path / "episodes").exists() else []


def test_write_makes_a_book_in_each_language(desk, tmp_path):
    code, prompts, made = desk(english(), chinese())
    assert code == 0 and folders(tmp_path) == ["2026-12-22-kettle", "2026-12-22-kettle-zh"] and len(prompts) == 2
    assert {key: made[key] for key in ("episode", "day", "number", "marker", "failed")} == {
        "episode": "2026-12-22-kettle", "day": "2026-12-22", "number": 2, "marker": "<!-- test-night-story 2026-12-22 test:1 -->", "failed": []}
    assert [book["language"] for book in made["books"]] == ["en", "zh"] and made["books"][1]["folder"].endswith("episodes/2026-12-22-kettle-zh")
    first, second = made["books"]
    assert sorted(path.name for path in (tmp_path / "episodes/2026-12-22-kettle").iterdir()) == ["check.json", "facts.json", "script.json"]
    day = {"day": read(first, "facts")["day"]}   # the page of the calendar needs it
    assert read(first, "script") == english() | day and read(second, "script") == chinese() | {"adapted_from": "2026-12-22-kettle"} | day
    report = read(first, "check")
    assert set(report) == {"problems", "names", "seconds", "tries"} and report["problems"] == [] and report["tries"] == 1 and 120 <= report["seconds"] <= 185
    assert "Language: en" in prompts[0] and "Adapt this set" not in prompts[0]
    assert "Language: zh" in prompts[1] and "Adapt this set" in prompts[1] and english()["logline"] in prompts[1]


def test_made_json_has_about(desk, folder):
    made = desk(english(title="The Loud Kettle", logline="It sings."), chinese())[2]
    assert set(made) == {"episode", "day", "number", "marker", "books", "failed", "about"} and made["about"].startswith("<!-- test-night-about 2026-12-22 ")
    assert topics.recent(settings.load(folder), made["about"], dt.date(2026, 12, 22)) == [{"day": "2026-12-22", "title": "The Loud Kettle", "logline": "It sings.", "news": ["A Kettle Learns to Whistle"]}]


def test_made_json_about_is_empty_without_a_book(desk):
    code, _, made = desk({}, {}, {}, {}, {}, {})
    assert code == 1 and made["books"] == [] and made["about"] == ""


def test_the_facts_are_the_shows_with_the_pitch_beside_them(desk):
    _, prompts, made = desk(english(), languages=["en"], note="focus on the price")
    facts = read(made["books"][0], "facts")
    assert set(facts) == {"fetched", "day", "rule", "story", "sections"} and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z", facts["fetched"]) and facts["day"] == write._day(facts["fetched"])
    assert facts["rule"] == write.RULE == "Every number, name and claim in the script comes from the sections below."
    assert facts["story"] == {"title": "A pitch with 99 in it", "why": "why", "angle": "angle", "hook": "hook", "joke": "joke", "note": "focus on the price"}
    assert facts["sections"][0]["title"] == "Test Wire: A Kettle Learns to Whistle (2026-12-21)" and "focus on the price" in prompts[0]


def test_the_pitch_proves_nothing(desk):
    code, prompts, _ = desk(*[english(logline="All 99 of them.")] * 3, languages=["en"])
    assert code == 1 and "logline: number 99 is not in the facts" in prompts[1]


def test_a_chinese_set_alone_is_not_adapted(desk, tmp_path):
    code, prompts, made = desk(chinese(adapted=False), languages=["zh"])
    assert code == 0 and folders(tmp_path) == ["2026-12-22-kettle-zh"] and "Adapt this set" not in prompts[0]
    assert "adapted_from" not in read(made["books"][0], "script")


@pytest.mark.parametrize("answers, made_in, failed_in", [
    ((english(), {}, {}, {}), "en", "zh"), (({}, {}, {}, chinese(adapted=False)), "zh", "en")])
def test_a_language_that_fails_is_left_out_and_reported(desk, tmp_path, answers, made_in, failed_in):
    code, _, made = desk(*answers)
    assert code == 0 and [book["language"] for book in made["books"]] == [made_in] and len(folders(tmp_path)) == 1
    assert [failed["language"] for failed in made["failed"]] == [failed_in] and "segments must be a list of 6 to 9 segments" in made["failed"][0]["problems"]


def test_with_no_book_nothing_is_left(desk, tmp_path, capsys):
    code, prompts, made = desk({}, {}, {}, languages=["en"])
    assert code == 1 and len(prompts) == 3 and folders(tmp_path) == [] and made["books"] == [] and len(made["failed"]) == 1
    assert all("Previous problems" in prompt and "segments must be a list" in prompt for prompt in prompts[1:]) and "Previous problems" not in prompts[0]
    assert "no English script passed the checks after 3 tries" in capsys.readouterr().err


def test_a_second_try_sees_its_last_answer_and_can_pass(desk):
    code, prompts, made = desk(english(logline="Forty-three legs."), english(), languages=["en"])
    assert code == 0 and "logline: number 43 is not in the facts" in prompts[1] and "Forty-three legs." in prompts[1]
    assert read(made["books"][0], "check")["tries"] == 2


@pytest.mark.parametrize("answer", ["text", None, [], 5])
def test_an_answer_that_is_no_object_is_a_refused_try(desk, answer):
    assert desk(answer, english(), languages=["en"])[0] == 0


def test_a_failing_service_is_asked_again_after_a_wait(desk, monkeypatch):
    waits = []
    monkeypatch.setattr(write.time, "sleep", waits.append)
    monkeypatch.setattr(write, "WAIT", 20)
    code, prompts, _ = desk(OSError("down"), OSError("down"), english(), languages=["en"])
    assert code == 0 and prompts[0] == prompts[1] == prompts[2] and waits == [20, 40]


def test_without_a_key_it_stops_at_once(desk, tmp_path):
    code, prompts, made = desk(llm.LlmError("OLLAMA_API_KEY is not set"), languages=["en"])
    assert code == 1 and len(prompts) == 1 and folders(tmp_path) == [] and "OLLAMA_API_KEY" in made["failed"][0]["problems"][0]


def test_too_little_news_stops_it(desk, folder, tmp_path, capsys):
    toml = folder / "show.toml"
    before = toml.read_text(encoding="utf-8")
    toml.write_text("min_words = 17\n" + before, encoding="utf-8")
    code, prompts, made = desk()
    said = "not enough facts: 16 words, 17 needed"
    assert code == 1 and prompts == [] and folders(tmp_path) == []
    out, err = capsys.readouterr()
    assert f"- {said}\n" in out and f"error: {said}\n" in err
    assert made["books"] == [] and made["failed"] == [{"language": language, "problems": [said]} for language in ("en", "zh")]
    toml.write_text("min_words = 16\n" + before, encoding="utf-8")
    assert desk(english(), languages=["en"])[0] == 0


def test_a_taken_name_gets_a_number_in_every_language(desk, tmp_path):
    (tmp_path / "episodes/2026-12-22-kettle-zh").mkdir(parents=True)
    _, _, made = desk(english(), languages=["en"])
    assert made["episode"] == "2026-12-22-kettle-2"
    _, _, made = desk(english(), chinese())
    assert made["episode"] == "2026-12-22-kettle-3"
    assert folders(tmp_path) == ["2026-12-22-kettle-2", "2026-12-22-kettle-3", "2026-12-22-kettle-3-zh", "2026-12-22-kettle-zh"]


@pytest.mark.parametrize("says", ["", "2026-12-22 --> <b>", "one\ntwo"])
def test_a_story_that_cannot_be_marked_is_reported(desk, folder, says, capsys):
    path = folder / "sources.py"
    path.write_text(path.read_text(encoding="utf-8") + f"\n\ndef mark(topic, facts, day):\n    return {says!r}\n", encoding="utf-8")
    code, _, made = desk(english(), languages=["en"])
    assert code == 0 and made["marker"] == "" and "::warning title=Test Night::" in capsys.readouterr().out


@pytest.mark.parametrize("picked", [[], {}, {"episode": "2026-12-22-x"}, PICKED | {"episode": "../up"}, PICKED | {"episode": ""}, PICKED | {"episode": 5},
                                    PICKED | {"day": "today"}, PICKED | {"languages": "en"}, PICKED | {"topic": []}])
def test_a_damaged_pick_is_refused(desk, picked, capsys):
    code, prompts, _ = desk(picked=picked)
    assert code == 2 and prompts == [] and "not a picked story" in capsys.readouterr().err


def test_a_missing_pick_file_is_an_error_not_a_traceback(folder, tmp_path, capsys):
    args = ["--pick", str(tmp_path / "none.json"), "--root", str(tmp_path), "--made", str(tmp_path / "made.json")]
    assert main(["write", "--show", str(folder), *args]) == 2 and "can't read" in capsys.readouterr().err


def test_a_mistake_in_the_shows_prompt_is_not_the_models(folder, desk):
    path = folder / "prompts.py"
    path.write_text(path.read_text(encoding="utf-8") + "\n\ndef script(facts, language, source):\n    raise TypeError('a mistake')\n", encoding="utf-8")
    with pytest.raises(TypeError, match="a mistake"):
        desk(english())


def test_words_and_free_name(tmp_path):
    assert write.words({"sections": [{"lines": ["one two"]}, {"lines": ["three", "four"]}]}) == 4 and write.free_name(tmp_path, "a") == "a"
    assert settings.LANGUAGES == {"en": "English", "zh": "Chinese"}


@pytest.fixture
def issue(folder, tmp_path):
    """The day's issue with four stories; the invented news knows the first three."""
    def story(n):
        return {"title": f"Story {n}", "sources": [SOURCE | {"key": f"test:{min(n, 3)}"}]}
    path = tmp_path / "issue.md"
    path.write_text(f'<!-- test-night-topics 2026-12-22 {json.dumps({"languages": ["en", "zh"], "topics": [story(n) for n in range(1, 5)]})} -->', encoding="utf-8")
    return path


@pytest.mark.parametrize("first, answers, code, episode, tries", [
    (1, [{}] * 3 + [english()], 0, "2026-12-22-story-2", 4), (1, [{}] * 6 + [english()], 0, "2026-12-22-story-3", 7), (1, [{}] * 9, 1, "2026-12-22-story-3", 9),
    (1, [english()], 0, "2026-12-22-kettle", 1), (3, [{}] * 3, 1, "2026-12-22-kettle", 3)])
def test_with_the_issue_the_next_stories_have_their_turn(desk, issue, capsys, first, answers, code, episode, tries):
    """Up to the third, in the languages and with the note of the first."""
    got, prompts, made = desk(*answers, issue=issue, number=first, languages=["en"], note="be kind")
    assert (got, made["episode"], len(prompts)) == (code, episode, tries) and [item["language"] for item in made["books"] or made["failed"]] == ["en"]
    out = capsys.readouterr().out
    assert out.count("no script for this story; trying story") == (tries - 1) // 3 and all("be kind" in prompt for prompt in prompts)


def test_the_run_reads_each_try_and_what_there_is(desk, tmp_path, monkeypatch):
    summary, output = tmp_path / "summary.md", tmp_path / "output.txt"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    desk({}, english(), {}, {}, {})
    said, given = summary.read_text(encoding="utf-8"), output.read_text(encoding="utf-8")
    assert said.startswith("## Story 2: A pitch with 99 in it\n### English\n- Try 1: ") and "\n  - segments must be a list of 6 to 9 segments\n" in said
    assert "- Try 2: passed\n- **Your legs**, about 2:0" in said and "/episodes/" not in said and said.count("- Try 3: ") == 1 and "\nproblem<<" not in given
    folder = (tmp_path / "episodes/2026-12-22-kettle").as_posix()
    assert "\ntest-night-2026-12-22-kettle\n" in given and json.dumps([{"language": "en", "folder": folder, "label": "English"}]) in given and f"\n{folder}\n" in given
    desk({}, {}, {}, languages=["zh"])
    assert "\nStory 2, Chinese: segments must be a list of 6 to 9 segments\n" in output.read_text(encoding="utf-8")


def test_a_story_whose_news_cannot_be_read_gives_way(desk, folder, issue, capsys):
    path = folder / "sources.py"
    path.write_text(path.read_text(encoding="utf-8").replace("def facts(topic):\n", "def facts(topic):\n    if topic['title'] != 'Story 3':\n        raise OSError('the <b>feed</b> is down')\n"), encoding="utf-8")
    code, prompts, made = desk(english(), issue=issue, number=1, languages=["en"])
    out = capsys.readouterr().out
    assert code == 0 and made["episode"] == "2026-12-22-story-3" and len(prompts) == 1 and out.count("- the &lt;b&gt;feed&lt;/b&gt; is down\n::warning title=Test Night::no script for this story; trying story ") == 2
    assert desk(number=1, languages=["en"])[0] == 2 and desk(issue=issue, number=3, languages=["en"])[0] == 2   # a pick, and the last one: the error itself
    assert capsys.readouterr().err.count("error: the <b>feed</b> is down\n") == 2


def test_the_models_words_are_shown_as_they_are(desk, capsys):
    desk(english(title="Hello\n::error::@you <!-- x -->", logline="**99**"), english(title="@you *win*"), languages=["en"])
    out = capsys.readouterr().out
    assert "\n::error" not in out and "<!--" not in out and "- **@\u200byou \\*win\\***, about" in out


def test_nothing_from_the_news_or_the_model_can_shape_the_page(desk, monkeypatch, capsys):
    monkeypatch.setattr(write.topics, "title", lambda topic: "<!-- @news")
    answers = iter([(["a <b>problem</b>"], []), ([], ["<i>Name</i>"])])
    monkeypatch.setattr(write.scripts, "check", lambda *given: next(answers))
    assert desk(english(), english(), languages=["en"])[0] == 0
    out = capsys.readouterr().out
    assert "## Story 2: &lt;!-- @\u200bnews\n" in out and "  - a &lt;b&gt;problem&lt;/b&gt;\n" in out and "names to read: &lt;i&gt;Name&lt;/i&gt;\n" in out


def test_an_english_set_keeps_the_hashtags_that_the_news_has(desk):
    code, prompts, made = desk(english(hashtags=["Kettle", "Ferrari"]), chinese(hashtags=["Kettle"]))
    first, second = made["books"]
    assert code == 0 and len(prompts) == 2 and read(first, "script")["hashtags"] == ["Kettle"] and "hashtags" not in read(second, "script")


def test_a_refused_try_shows_the_model_its_hashtags_again(desk):
    code, prompts, made = desk(english(hashtags=["Kettle"], title=""), english(hashtags=["Kettle"]), chinese())
    assert code == 0 and '"hashtags": ["Kettle"]' in prompts[1] and read(made["books"][0], "script")["hashtags"] == ["Kettle"]


@pytest.fixture
def spans(tmp_path, monkeypatch):
    """The notes of the last `write`: its spans by name, a list for each."""
    monkeypatch.setenv("RUN_NOTES", str(tmp_path / "notes"))
    monkeypatch.setenv("OLLAMA_API_KEY", "key-word")

    def read():
        out = {}
        for one in Notes.model_validate_json((tmp_path / "notes/2-write.json").read_text(encoding="utf-8")).spans:
            out.setdefault(one.name, []).append(one)
        return out
    return read


def test_story_and_try_spans_are_nested(desk, spans):
    desk(english(logline="Forty-three legs."), english(), {"lines": []}, chinese(), {"lines": []})
    (stage,), (story,), (first, chinese_one), (second,), calls, named = (spans()[name] for name in ("Write the script", "Story 2", "Try 1", "Try 2", "Ask the model", "Name the facts"))
    assert story.parent_id == stage.span_id and story.attributes == {"title": "A pitch with 99 in it"} and {one.parent_id for one in (first, second, chinese_one)} == {story.span_id}
    assert [(one.status, one.description, one.attributes) for one in (first, second, chinese_one)] == [("ERROR", "1 problem(s)", {"language": "en"}), ("OK", "", {"language": "en"}), ("OK", "", {"language": "zh"})]
    assert [one.parent_id for one in calls] == [first.span_id, second.span_id, named[0].span_id, chinese_one.span_id, named[1].span_id] and stage.status == "OK"
    assert "number 43 is not in the facts" in first.events[0].attributes["text"]


def test_a_refused_try_keeps_its_answer(desk, spans):
    desk(english(logline="Forty-three legs."), english(), languages=["en"])
    first, second, _ = (one.call for one in spans()["Ask the model"])
    assert first.answer == english(logline="Forty-three legs.") and second.answer == english()
    assert "Language: en" in first.prompt and second.continues == spans()["Ask the model"][0].span_id and "number 43 is not in the facts" in second.prompt and "Language: en" not in second.prompt


def test_the_notes_say_why_no_script_was_made(desk, spans):
    code, *_ = desk({}, {}, OSError("a private address"), languages=["en"])
    found = spans()
    (stage,), (story,), (last,) = found["Write the script"], found["Story 2"], found["Try 3"]
    assert code == 1 and (stage.status, story.status, story.description, story.private) == ("ERROR", "ERROR", "no script passed its checks", write.UNUSED)
    assert stage.description.startswith("Story 2, English: ") and last.description == "the model did not answer (OSError)" and "private address" not in str(found)


def test_enough_facts_rule_is_recorded(desk, folder, spans):
    desk(english(), languages=["en"])
    (story,), (first,) = spans()["Story 2"], spans()["Try 1"]
    assert [(rule.name, rule.passed) for rule in story.rules] == [("Enough facts", True)] and len(first.rules) == 6 and all(rule.passed for rule in first.rules)
    toml = folder / "show.toml"
    toml.write_text("min_words = 17\n" + toml.read_text(encoding="utf-8"), encoding="utf-8")
    desk()
    (story,) = spans()["Story 2"]
    (rule,) = story.rules
    assert (rule.needed, rule.found, rule.passed) == ("17 words", "16 words", False) and [story.description] == rule.problems == ["not enough facts: 16 words, 17 needed"]


def test_failed_story_before_a_passing_one_keeps_both(desk, folder, tmp_path, spans):
    """The articles of the first stay in the run; those of the second are in the episode's folder anyway."""
    (folder / "sources.py").write_text((folder / "sources.py").read_text(encoding="utf-8").replace('"text": [WORDS]}', '"text": [WORDS, f"Only in item {n}."]}'), encoding="utf-8")
    stories = [TOPIC | {"title": f"Story of item {n}", "sources": [SOURCE | {"key": f"test:{n}"}]} for n in (1, 2)]
    (tmp_path / "issue.md").write_text(f'<!-- test-night-topics 2026-12-22 {json.dumps({"languages": ["en"], "topics": stories})} -->', encoding="utf-8")
    code, *_ = desk({}, {}, {}, english(), picked=PICKED | {"number": 1, "languages": ["en"], "topic": stories[0]}, issue=tmp_path / "issue.md")
    found, text = spans(), (tmp_path / "notes/2-write.json").read_text(encoding="utf-8")
    (one,), (two,), calls = found["Story 1"], found["Story 2"], [span.call for span in found["Ask the model"]]
    assert code == 0 and (one.status, one.private, two.status, two.private) == ("ERROR", write.UNUSED, "OK", "")
    assert [span.parent_id for name in ("Try 1", "Try 2", "Try 3") for span in found[name]] == [one.span_id, two.span_id, one.span_id, one.span_id]
    assert [bool(call.prompt) for call in calls] == [False, False, False, True, True] and "Only in item 2." in calls[3].prompt and "Only in item 1." not in text
    assert all(call.prompt_letters > 100 for call in calls) and [call.answer for call in calls[:3]] == [{}] * 3


def test_evidence_and_rules_are_saved_on_the_try_span(desk, spans):
    named = {"lines": [{"part": 1, "line": 1, "facts": [1]}, {"part": 1, "line": 2, "facts": []}]}
    code, prompts, made = desk({}, english(), named, chinese(), OSError("no answer"))
    first, second = spans()["Name the facts"]
    assert code == 0 and len(made["books"]) == 2 and [prompt.startswith("Name the facts") for prompt in prompts] == [False, False, True, False, True]
    assert [(one.part, one.line, one.facts) for one in first.evidence] == [(1, 1, [1]), (1, 2, [])] and first.attributes == {"language": "en"}
    assert [rule.name for rule in first.rules] == ["named facts exist", "every line about the news has a fact"] and first.parent_id == spans()["Story 2"][0].span_id
    assert second.evidence == [] and (second.status, second.description, second.attributes) == ("ERROR", "OSError", {"language": "zh"})


def test_evidence_failure_warns_once_and_script_is_saved(desk, spans, capsys):
    code, _, made = desk({}, english(), OSError("no answer"), chinese(), {"lines": []})
    assert code == 0 and len(made["books"]) == 2 and capsys.readouterr().out.count("no facts are named behind the lines (OSError)") == 1


def test_evidence_does_not_change_the_saved_script(desk, spans, monkeypatch):
    def read(made):
        return [(Path(book["folder"]) / "script.json").read_text(encoding="utf-8").replace(made["episode"], "") for book in made["books"]]   # a second folder has a -2
    wrong = {"lines": [{"part": 1, "line": 1, "facts": [999]}, {"part": 1, "line": 2, "facts": []}]}
    asked = read(desk(english(), wrong, chinese(), wrong)[2])
    assert len(asked) == 2 and not spans()["Name the facts"][0].rules[0].passed
    monkeypatch.delenv("RUN_NOTES")
    assert read(desk(english(), chinese())[2]) == asked


def test_without_run_notes_evidence_is_not_called(desk, monkeypatch):
    monkeypatch.setattr("vdlc_shows.sourced.evidence", None)
    code, prompts, _ = desk(english(), chinese())
    assert code == 0 and len(prompts) == 2


@pytest.mark.parametrize("clock, expected", [("2027-01-01T20:17:00+00:00", "2027-01-02"), ("2027-01-02T01:29:00+00:00", "2027-01-02"), ("2027-12-31T20:17:00+00:00", "2028-01-01")])
def test_the_day_is_four_hours_after_the_run(folder, monkeypatch, clock, expected):
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromisoformat(clock)
    show = settings.load(folder)
    monkeypatch.setattr(show.module("sources"), "facts", lambda topic: {})
    monkeypatch.setattr(write.dt, "datetime", Clock)
    sheet = write.collect(show, TOPIC, "")
    assert sheet["day"] == expected and sheet["fetched"] == clock[:16] + "Z"


def test_the_saved_script_carries_the_fact_sheets_day(desk):
    _, _, made = desk(english(day="1999-01-01"), languages=["en"])
    day = read(made["books"][0], "facts")["day"]
    assert read(made["books"][0], "script")["day"] == day != "1999-01-01" and re.fullmatch(r"\d{4}-\d\d-\d\d", day)
