"""What a script must be before anything is recorded."""
from __future__ import annotations

import copy

import pytest
from vdlc_shows import scripts, settings, timing, trace
from vdlc_shows.record import Notes

FACTS = {"fetched": "2026-12-22T13:47Z", "rule": "447", "story": {"title": "A pitch with 99 in it"}, "sources": [{"title": "847"}],
         "sections": [{"title": "Test Wire: The chair costs $80 (2026-12-21)", "lines": ["Strava now costs $80 a year. Kettle Club won."]}]}


def valid(language="en"):
    """Six segments of four lines: about two minutes without a laugh."""
    cards = [{"type": "title", "title": "Strava", "subtitle": "A summary"}, {"type": "stat", "big": "$80", "label": "a year"},
             {"type": "list", "title": "Supplied", "items": ["The legs", "The rain"]},
             {"type": "score", "away": {"name": "Kettle", "score": 2}, "home": {"name": "Chair", "score": 1}}]
    text = "请把腿放在椅子里面直到更新完成为止，这把椅子不接受任何意见。" if language == "zh" else "please keep your legs inside the chair until the update has finished"
    titles = ("你的腿", "一段很短的脱口秀。", "完", "短钩子") if language == "zh" else ("Your legs", "A short set.", "The end", "A short hook")
    script = {"lang": language, "title": titles[0], "logline": titles[1], "end_card": [titles[2]],
              "segments": [{"name": f"Part {'abcdef'[i]}", "hook": titles[3], "card": copy.deepcopy(cards[i % 4]),
                            "lines": [{"text": text, "mood": "deadpan"} for _ in range(3 if language == "zh" else 4)]} for i in range(6)]}
    return script | ({"names": [{"en": "Strava", "zh": "斯特拉瓦"}]} if language == "zh" else {})


@pytest.fixture
def show(folder):
    return settings.load(folder)


@pytest.fixture
def problems(show):
    def found(change=None, facts=FACTS, language="en"):
        script = valid(language)
        if change:
            change(script)
        return scripts.check(show, script, facts, language)[0]
    return found


def put(*path, value):
    """A change that sets one field: put("segments", 0, "hook", value="...")."""
    def change(script):
        for step in path[:-1]:
            script = script[step]
        script[path[-1]] = value
    return change


def line(**fields):
    return lambda script: script["segments"][0]["lines"][0].update(fields)


@pytest.mark.parametrize("language", ["en", "zh"])
def test_a_valid_script_has_no_problems(problems, language):
    assert problems(language=language) == []


def test_names_to_read_are_not_problems(show):
    script = valid()
    script["segments"][0]["lines"][0]["text"] = "Yes, Pip’s own chair met Strava and Om Lahore. Thirty-four updates later it"
    script["segments"][0]["hook"] = "WHAT A LOUD CHAIR"
    got, names = scripts.check(show, script, FACTS | {"sections": [*FACTS["sections"], {"title": "", "lines": ["34"]}]}, "en")
    assert got == [] and names == ["Om", "Lahore", "Supplied"]
    assert scripts.check(show, valid("zh"), FACTS, "zh")[1] == ["斯特拉瓦 = Strava"]


def test_hook_and_end_card_limits(problems):
    assert problems(put("segments", 0, "hook", value="H" + "o" * 39)) == []
    assert "41 letters" in problems(put("segments", 0, "hook", value="H" + "o" * 40))[0]
    assert problems(put("segments", 0, "hook", value="字" * 20), language="zh") == []
    assert "42 letters; at most 40 (20 Chinese characters)" in problems(put("segments", 0, "hook", value="字" * 21), language="zh")[0]
    for end in ([], ["one", "two", "three", "four"], "The end", {"a": "b"}, [""], [5]):
        assert "end_card" in problems(put("end_card", value=end))[0], end


def test_length_is_the_shows_and_says_how_much_to_change(show, problems):
    def every(text):
        def change(script):
            for segment in script["segments"]:
                for each in segment["lines"]:
                    each["text"] = text
        return change
    (short,), (long,) = problems(every("please keep your legs inside the old chair")), problems(every("word " * 20))
    low, high = show.seconds
    assert f"it must run {low} to {high}: add about" in short and "words" in short and f"it must run {low} to {high}: cut about" in long
    (short,) = problems(every("请把腿放好。"), language="zh")
    assert "add about" in short and "Chinese characters" in short


def test_segments_lines_and_moods(problems):
    assert "segments must be a list of 6 to 9" in problems(lambda script: script["segments"].pop())[0]
    assert "segments must be a list of 6 to 9" in problems(lambda script: script["segments"].extend(valid()["segments"][:4]))[0]
    assert "segment 1 lines must be a list of 1 to 4" in problems(put("segments", 0, "lines", value=[]))[0]
    assert "segment 1 lines must be a list of 1 to 4" in problems(lambda script: script["segments"][0]["lines"].append({"text": "More.", "mood": "happy"}))[0]
    assert "segment 1 line 1 mood" in problems(line(mood="sad"))[0]


def test_beats_are_words_the_room_knows(problems):
    assert "words, not a number" in problems(line(beat=1))[0]
    assert "beat must contain one of laugh" in problems(line(beat="silly"))[0] and "beat must" in problems(line(beat="观众大笑"))[0]
    for beat in timing.BEATS:
        assert problems(line(beat=f"A big {beat.upper()}")) == [], beat


@pytest.mark.parametrize("number, field, value, found", [
    (0, "type", "quote", "type must be one of title, stat, list, score"), (0, "type", ["title"], "type must be one of"), (0, "title", "x" * 29, "at most 28"),
    (0, "subtitle", "x" * 61, "at most 60"), (0, "subtitle", 3, "must be text"), (1, "big", "x" * 8, "at most 7"), (1, "label", None, "must be text"),
    (2, "items", ["one"], "2 to 4"), (2, "items", ["one"] * 5, "2 to 4"), (2, "items", ["one", "x" * 31], "at most 30"),
    (3, "away", {"name": "x" * 15, "score": 2}, "away name has 15 letters; at most 14"), (3, "away", {"name": "Kettle", "score": "2"}, "whole number"),
    (3, "away", {"name": "Kettle", "score": True}, "whole number"), (3, "home", "Yes", "must be an object with name, score")])
def test_a_card_follows_the_shows_cards(problems, number, field, value, found):
    got = problems(put("segments", number, "card", field, value=value))
    assert len(got) == 1 and found in got[0] and f"segment {number + 1} card" in got[0]


def test_an_optional_card_field_may_be_absent(problems):
    assert problems(lambda script: script["segments"][0]["card"].pop("subtitle")) == []
    assert "title must be text" in problems(lambda script: script["segments"][0]["card"].pop("title"))[0]


@pytest.mark.parametrize("bad", ["text", 5, None, True, [], {}, [None], [5], {"a": 5}])
def test_wrong_types_do_not_raise(show, problems, bad):
    places = [("title",), ("logline",), ("end_card",), ("segments",), ("segments", 0), ("segments", 0, "name"), ("segments", 0, "hook"), ("segments", 0, "card"),
              ("segments", 0, "card", "title"), ("segments", 0, "lines"), ("segments", 0, "lines", 0), ("segments", 0, "lines", 0, "text"),
              ("segments", 0, "lines", 0, "mood"), ("segments", 0, "lines", 0, "beat"), ("segments", 0, "lines", 0, "direction"),
              ("segments", 2, "card", "items"), ("segments", 3, "card", "away"), ("segments", 3, "card", "away", "score")]
    text = {("title",), ("logline",), ("segments", 0, "name"), ("segments", 0, "hook"), ("segments", 0, "card", "title"), ("segments", 0, "lines", 0, "text"),
            ("segments", 0, "lines", 0, "direction")}
    for place in places:
        assert problems(put(*place, value=bad)) or bad == "text" and place in text, place
    assert scripts.check(show, bad, FACTS, "en")[0] and scripts.tidy(bad, show.module("checks").CARDS) is not None
    for facts in (bad, {"sections": bad}):
        assert "there are no facts to check the script against" in scripts.check(show, valid(), facts, "en")[0]
    for key in ("names", "adaptation"):
        assert scripts.check(show, valid("zh") | {"adapted_from": "x", key: bad}, FACTS, "zh")[0]


def test_a_number_must_be_in_the_sections(problems):
    text = "80 or 99 and 0 1 2 3 of your legs stay inside the chair"
    assert problems(line(text=text)) == ["segment 1 line 1 text: number 99 is not in the facts"]
    for place in (("title",), ("logline",), ("end_card", 0), ("segments", 0, "hook"), ("segments", 0, "card", "subtitle"), ("segments", 2, "card", "items", 1),
                  ("segments", 3, "card", "away", "name")):
        assert [problem for problem in problems(put(*place, value="Press 43")) if "number 43 is not in the facts" in problem], place
    assert problems(put("segments", 3, "card", "away", "score", value=7)) == ["segment 4 card: number 7 is not in the facts"]
    assert "number 99 is not in the facts" in problems(line(text="请把腿放在椅子里面九十九次，这把椅子不接受任何意见。"), language="zh")[0]


@pytest.mark.parametrize("number", [47, 447, 847, 21])
def test_a_time_a_link_or_the_day_of_an_item_is_no_source(problems, number):
    assert problems(line(text=f"in 2026 all {number} legs stay inside the chair until it has finished")) == [f"segment 1 line 1 text: number {number} is not in the facts"]


def test_the_show_can_add_proof_and_rules_of_its_own(show, problems, monkeypatch):
    checks = show.module("checks")
    assert "number 43" in problems(line(text="43 legs stay inside the chair until the update has finished"))[0]
    monkeypatch.setattr(checks, "proof", lambda facts: ["43 legs"], raising=False)
    assert problems(line(text="43 legs stay inside the chair until the update has finished")) == []
    assert problems(line(text="the teapot must stay inside the chair until the update has finished")) == ["Pip never says teapot"]


def test_the_shows_rules_see_only_a_script_of_the_right_shape(show, problems, monkeypatch):
    monkeypatch.setattr(show.module("checks"), "problems", lambda script, facts, language: [str(script["segments"][0]["lines"][0]["text"].upper())])
    assert problems(line(text=None)) == ["segment 1 line 1 text must be text"]


def test_each_set_is_in_its_language(problems):
    assert problems(line(text="请 keep your legs inside the chair until the update has finished"))[0] == "segment 1 line 1 text must be in English"
    assert "segment 1 line 1 text must be in Chinese" in problems(line(text="Please keep your legs 里面"), language="zh")
    assert problems(put("segments", 0, "card", "title", value="Strava"), language="zh") == []   # a card may hold only names and numbers


def test_a_chinese_set_lists_its_names_as_the_facts_spell_them(problems):
    assert "names must list" in problems(lambda script: script.pop("names"), language="zh")[0]
    assert "'Stravva' is not in the facts" in problems(put("names", 0, "en", value="Stravva"), language="zh")[0]
    assert 'needs "en" and "zh"' in problems(put("names", 0, "zh", value=""), language="zh")[0]


def test_an_adapted_set_says_what_it_changed(problems):
    note = {"en": "a", "zh": "甲", "why": "c"}
    for notes, wrong in (([note] * 4, True), ([note] * 5, False), ([note] * 16, False), ([note] * 17, True), ([{"en": "a"}] * 5, True), (None, True)):
        got = problems(lambda script, notes=notes: script.update(adapted_from="x", adaptation=notes), language="zh")
        assert bool(got) == wrong and all("adaptation must be a list of 5 to 16" in problem for problem in got), notes


def test_tidy_keeps_only_a_scripts_fields(show):
    cards, answer = show.module("checks").CARDS, valid() | {"notes": "mine", "speech": 1}
    answer["segments"][0]["lines"][0] |= {"speech": 500, "say": "something unchecked", "beat": None, "direction": ""}
    answer["segments"][0]["card"] |= {"subtitle": None, "big": "$99"}
    answer["segments"][3]["card"]["away"] = {"name": 1860, "score": " 2 ", "logo": "x"}
    answer["segments"][1]["lines"][0]["beat"] = "Big Laugh"
    got = scripts.tidy(answer, cards)
    assert set(got) == {"title", "logline", "end_card", "segments"} and got["segments"][0]["lines"][0] == valid()["segments"][0]["lines"][0]
    assert got["segments"][0]["card"] == {"type": "title", "title": "Strava"} and got["segments"][3]["card"]["away"] == {"name": "1860", "score": 2}
    assert got["segments"][1]["lines"][0]["beat"] == "big laugh"
    chinese = scripts.tidy(valid("zh"), cards)
    assert chinese["names"] == valid("zh")["names"] and chinese | {"lang": "zh"} == valid("zh")


@pytest.mark.parametrize("answer", ["text", None, [], 5])
def test_an_answer_that_is_no_object_is_an_empty_script(answer):
    assert scripts.tidy(answer, {}) == {}


@pytest.mark.parametrize("wanted, tags", [
    (["Strava", "Kettle Club", "chair"], ["Strava", "KettleClub"]), (["#strava", "kettle-club"], ["Strava", "KettleClub"]), ("Strava", ["Strava"]),
    (["Ferrari", "Ket", "YearKettle", "Kettle"], ["Kettle"]),   # not in the news, a part of a word, the words of two sentences
    (["80", "2026", "", "!", None, 7, {"a": "Strava"}], ["Strava"]), (["Strava", "STRAVA", "Chair"], ["Strava", "Chair"]),
    (["pitch", "Vinicius", "x" * 40], []), (None, []), (7, [])])   # the pitch is no proof
def test_hashtags_are_words_of_the_news(show, wanted, tags):
    assert scripts.hashtags(show, wanted, FACTS) == tags


def test_an_accent_is_no_difference_and_the_shows_own_hashtags_come_last(show):
    from dataclasses import replace
    facts = {"sections": [{"title": "Loan", "lines": ["Arsenal want Vinícius Júnior."]}]}
    assert scripts.hashtags(show, ["Vinicius", "Vinícius", "Arsenal", "Junior"], facts) == ["Vinicius", "Arsenal"]
    assert scripts.hashtags(replace(show, hashtags=("Comedy", "arsenal")), ["Arsenal"], facts) == ["Arsenal", "Comedy"]
    assert scripts.hashtags(replace(show, hashtags=("Comedy",)), None, {}) == ["Comedy"]


def test_rules_are_named_and_in_order(show):
    found = scripts.rules(show, valid(), FACTS, "en")
    assert [rule.name for rule in found] == ["facts", "shape", "length", "language", "numbers", "the show's own"] and all(rule.passed and rule.problems == [] for rule in found)
    assert [(rule.needed, rule.found) for rule in found if rule.name in ("facts", "length", "numbers")] == [
        ("something to check the set against", "2 texts"), ("120 to 185 seconds", f"{timing.length(valid()):.0f} seconds"), ("no number that is not in the facts", "none")]
    assert found[1].found == "6 segments" and found[3].needed == "English" and found[3].found.startswith("0 of ")


@pytest.mark.parametrize("change, name, found, said", [
    (line(text="It cost 43 and 44, yes 43."), "numbers", "43, 44", "segment 1 line 1 text: number 43 is not in the facts"), (line(text="请把腿"), "language", "1 of 46 texts have Chinese characters", "segment 1 line 1 text must be in English"),
    (put("segments", 0, "hook", value=5), "shape", "6 segments", "segment 1 hook must be text"), (put("segments", 0, "lines", value=[]), "length", None, None)])
def test_a_rule_says_what_it_found_and_what_is_wrong(show, change, name, found, said):
    script = valid()
    change(script)
    rules = {rule.name: rule for rule in scripts.rules(show, script, FACTS, "en")}
    if said:
        assert rules[name].found == found and not rules[name].passed and said in rules[name].problems
    if not rules["shape"].passed:
        assert (rules["the show's own"].passed, rules["the show's own"].problems, rules["the show's own"].found) == (False, [], "not asked, because the shape is not right")


@pytest.mark.parametrize("change", [None, line(text="It cost 43."), put("segments", 0, "hook", value=5), put("segments", value=None)])
def test_check_returns_the_same_answers_and_records_rules(show, tmp_path, monkeypatch, change):
    script = valid()
    if change:
        change(script)
    alone = scripts.check(show, script, FACTS, "en")
    monkeypatch.setenv("RUN_NOTES", str(tmp_path))
    with trace.stage("write"), trace.span("Try 1"):
        assert scripts.check(show, script, FACTS, "en") == alone
    rules = Notes.model_validate_json((tmp_path / "2-write.json").read_text(encoding="utf-8")).spans[1].rules
    assert len(rules) == 6 and [problem for rule in rules for problem in rule.problems] == alone[0] and bool(alone[0]) == bool(change)


def with_calendars(*numbers, segments=6, **texts):
    """A set with a page of the calendar as the card of these segments."""
    script = valid()
    script["segments"] += [copy.deepcopy(script["segments"][0]) for _ in range(segments - 6)]
    for number in numbers:
        script["segments"][number - 1]["card"] = {"type": "calendar", "good": "Checking the table twice", "avoid": "Booking a victory parade"} | texts
    return script


def shape(show, script):
    checks = show.module("checks")
    return scripts._shape(script, checks.CARDS, checks.HOOK)


def test_two_calendars_are_refused(show):
    assert shape(show, with_calendars(2, 5)) == ["a set has one calendar at most"]


def test_a_calendar_out_of_place_is_named(show):
    assert shape(show, with_calendars(2, segments=7)) == ["segment 2: the calendar belongs in the last segment but one"]
    assert shape(show, with_calendars(7, segments=7)) == ["segment 7: the calendar belongs in the last segment but one"]


@pytest.mark.parametrize("segments", [6, 7, 8, 9])
def test_one_calendar_in_the_last_segment_but_one_passes(show, segments):
    script = with_calendars(segments - 1, segments=segments)
    assert shape(show, script) == [] and scripts.calendars(script) == [segments - 1]


def test_a_set_without_a_calendar_passes(show):
    assert shape(show, valid()) == [] and scripts.calendars(valid()) == []
    for broken in ({}, {"segments": 5}, {"segments": [None, {"card": "calendar"}, {"card": {}}]}):
        assert scripts.calendars(broken) == [] and not any("the calendar" in problem or "one calendar" in problem for problem in shape(show, broken))


def test_a_long_calendar_text_is_refused(show):
    for key in ("good", "avoid"):
        found = scripts.check(show, with_calendars(5, **{key: "x" * 31}), FACTS, "en")[0]
        assert found == [f"segment 5 card {key} has 31 letters; at most 30"]
    assert scripts.check(show, with_calendars(5, avoid="Waiting 12 more years"), FACTS, "en")[0] == ["segment 5 card avoid: number 12 is not in the facts"]


def test_a_top_level_day_is_not_a_problem(problems):
    assert problems(lambda script: script.update(day="2027-01-02")) == []
