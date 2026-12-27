"""The day's stories, their issue and a pick. The model is replaced."""
from __future__ import annotations

import datetime as dt
import json

import pytest
from vdlc_shows import llm, settings, topics, trace
from vdlc_shows.__main__ import main
from vdlc_shows.record import Notes

DAY = dt.date(2026, 12, 22)
BOTH = ("en", "zh")


@pytest.fixture
def show(folder):
    return settings.load(folder)


def item(n=1, title="A title", words=100, **more):
    return {"key": f"test:{n}", "source": "Wire", "title": title, "url": f"https://example.com/{n}", "date": "2026-12-22", "text": [" ".join(["word"] * words)]} | more


def story(*numbers, **more):
    return {"items": list(numbers), "title": f"Story {numbers[0]}", "why": "w", "angle": "a", "hook": "h", "joke": "j"} | more


@pytest.fixture
def model(monkeypatch):
    def answers(*stories):
        prompts = []
        monkeypatch.setattr(llm, "available", lambda: True)
        monkeypatch.setattr(llm, "chat_json", lambda prompt, name: prompts.append((prompt, name)) or {"stories": list(stories)})
        return prompts
    return answers


@pytest.fixture
def silent(monkeypatch):
    monkeypatch.setattr(llm, "available", lambda: False)


@pytest.fixture
def noted(tmp_path, monkeypatch):
    """The spans that a function leaves in the notes, without the command's own; the model gives this answer."""
    def run(answer, function):
        monkeypatch.setenv("RUN_NOTES", str(tmp_path / "notes"))
        monkeypatch.setenv("OLLAMA_API_KEY", "key-word")
        monkeypatch.setattr(llm, "_send", lambda prompt, name, timeout: {"message": {"content": json.dumps(answer)}})
        with trace.stage("find"):
            function()
        return Notes.model_validate_json((tmp_path / "notes/1-find.json").read_text(encoding="utf-8")).spans[1:]
    return run


def test_made_reads_only_this_shows_markers(show):
    text = "a <!-- test-night-story 2026-12-21 test:1  test:2 -->\n<!-- other-story 2026-12-21 test:3 --><!-- test-night-story soccer/eng.1:5:before 2026-12-20 -->"
    assert topics.made(show, text) == ["2026-12-21 test:1 test:2", "soccer/eng.1:5:before 2026-12-20"] and topics.made(show, "") == []


def test_suggest_returns_eight_stories_with_fields(show, model, monkeypatch):
    prompts = model(*[story(n) for n in range(1, 11)])
    chosen = topics.suggest(show, [item(n) for n in range(1, 11)], [])
    assert len(chosen) == 8 and all(set(one) == {"items", "title", "why", "angle", "hook", "joke", "sources"} for one in chosen)
    monkeypatch.setattr(show.module("sources"), "arrange", lambda stories, items, made: [len(stories), made])
    assert topics.suggest(show, [item(n) for n in range(1, 11)], ["2026-12-21 test:0"]) == [8, ["2026-12-21 test:0"]]
    assert '"n": 10' in prompts[0][0] and prompts[0][1] == show.text_model


@pytest.mark.parametrize("answers, expected", [
    ((story(1, 1, 99), story(99), {"items": "all"}, "nonsense", story("2", None)), [[1], [2]]),   # unknown and repeated numbers
    ((story(1), story(1, 2), story(1)), [[1], [2]]),                                             # an item is in one story
])
def test_suggest_keeps_known_items_once(show, model, answers, expected):
    model(*answers)
    assert [one["items"] for one in topics.suggest(show, [item(1), item(2)], [])] == expected


def test_model_call_is_under_a_private_choose_the_stories_span(show, noted, tmp_path):
    choose, call = noted({"stories": [story(1)]}, lambda: topics.suggest(show, [item(1, text=["ONLY IN THE ARTICLE " * 20])], []))
    assert (choose.name, choose.private, choose.status, call.name, call.parent_id) == ("Choose the stories", topics.ARTICLES, "OK", "Ask the model", choose.span_id)
    assert call.call.prompt == "" and call.call.prompt_letters > 100 and call.call.answer == {"stories": [story(1)]}
    assert "ONLY IN THE ARTICLE" not in (tmp_path / "notes/1-find.json").read_text(encoding="utf-8")


def test_enough_facts_rule_is_recorded_for_each_story_the_model_chose(folder, noted):
    toml = folder / "show.toml"
    toml.write_text("min_words = 90\n" + toml.read_text(encoding="utf-8"), encoding="utf-8")
    show = settings.load(folder)
    choose, _ = noted({"stories": [story(1), story(2), story(9)]}, lambda: topics.suggest(show, [item(1, words=20), item(2)], []))
    assert [(rule.name, rule.needed, rule.found, rule.passed) for rule in choose.rules] == [("Enough facts", "90 words", "Story 1: 22 words", False), ("Enough facts", "90 words", "Story 2: 102 words", True)]


def test_suggest_keeps_at_most_six_items(show, model):
    model(story(*range(1, 9)))
    assert topics.suggest(show, [item(n) for n in range(1, 9)], [])[0]["items"] == [1, 2, 3, 4, 5, 6]


def test_suggest_drops_short_stories_and_frees_their_items(folder, model):
    toml = folder / "show.toml"
    toml.write_text("min_words = 90\n" + toml.read_text(encoding="utf-8"), encoding="utf-8")
    show = settings.load(folder)
    model(story(1, title="Two words"), story(2, title="Two words"))
    assert [one["items"] for one in topics.suggest(show, [item(1, words=87), item(2, words=88)], [])] == [[2]]
    model(story(1), story(1, 2))
    assert [one["items"] for one in topics.suggest(show, [item(1, words=20), item(2)], [])] == [[1, 2]]


@pytest.mark.parametrize("title", ["", None, "  ", ["x"]])
def test_suggest_fills_missing_title_from_first_item(show, model, title):
    model(story(1, title=title, why=None))
    (chosen,) = topics.suggest(show, [item(1)], [])
    assert chosen["title"] == "A title" and chosen["why"] == "" and "text" not in chosen["sources"][0]


def test_without_the_model_the_show_makes_the_list(show, model, monkeypatch, capsys):
    items = [item(1, "Old", date="2026-12-20"), item(2, "New")]
    model(story(99))
    assert [one["title"] for one in topics.suggest(show, items, [])] == ["New", "Old"]

    def broken(prompt, name):
        raise OSError("SECRET down")
    monkeypatch.setattr(llm, "chat_json", broken)
    assert [one["title"] for one in topics.suggest(show, items, [])] == ["New", "Old"]
    out = "".join(capsys.readouterr())
    assert out.count("Test Night topics") == 2 and "SECRET" not in out
    monkeypatch.setattr(llm, "available", lambda: False)
    assert len(topics.suggest(show, [item(n) for n in range(1, 12)], [])) == 8 and "Test Night topics" not in "".join(capsys.readouterr())


def test_a_mistake_in_the_shows_prompt_is_not_the_models(show, model, monkeypatch):
    model(story(1))
    monkeypatch.setattr(show.module("prompts"), "topics", lambda items: {}["unknown"])
    with pytest.raises(KeyError, match="unknown"):
        topics.suggest(show, [item(1)], [])


def test_markdown_ends_with_json_without_text(show, silent):
    found = topics.suggest(show, [item(1, title="Chips [new]", text=["SECRET_ARTICLE_TEXT " * 100])], [])
    found[0]["sources"][0]["text"] = ["SECRET_ARTICLE_TEXT"]
    body = topics.markdown(show, DAY, found, BOTH)
    last = body.splitlines()[-1]
    assert last.startswith("<!-- test-night-topics 2026-12-22 ") and last.endswith(" -->") and "SECRET_ARTICLE_TEXT" not in body
    data = json.loads(last.removeprefix("<!-- test-night-topics 2026-12-22 ").removesuffix(" -->"))
    assert set(data) == {"date", "languages", "topics"} and data["languages"] == ["en", "zh"] and data["topics"][0]["sources"][0]["key"] == "test:1"
    assert "[Chips \\[new\\]](<https://example.com/1>)" in body and "Language: All." in body and "made without the model" in body


def test_the_show_can_write_its_own_lines_around_a_pitch(show, model, monkeypatch):
    model(story(1))
    found = topics.suggest(show, [item(1)], [])
    assert "- **Comedy angle:** a\n" in topics.markdown(show, DAY, found, ("zh",)) and "Language: Chinese." in topics.markdown(show, DAY, found, ("zh",))
    sources = show.module("sources")
    monkeypatch.setattr(sources, "above", lambda one: f"Above {one['title']}", raising=False)
    monkeypatch.setattr(sources, "below", lambda one: "Below", raising=False)
    body = topics.markdown(show, DAY, found, BOTH)
    assert body.index("### 1. Story 1") < body.index("Above Story 1") < body.index("Why it's hot") < body.index("Below") and "**Sources:**" not in body
    assert "made without the model" not in body


def test_read_topics_gives_back_what_markdown_wrote(show, silent):
    found = topics.suggest(show, [item(1, title="Ends --> here -- or {not} --"), item(2, title="Ünïcode 4K 中文")], [])
    body = topics.markdown(show, DAY, found, ("en",))
    assert body.count("-->") == 2   # the title in the list, and the end of the data
    assert topics.read_topics(show, body) == (DAY, ("en",), found) == topics.read_topics(show, body.replace("\n", "\r\n"))
    empty = topics.markdown(show, DAY, [], BOTH)
    assert "No story today" in empty and topics.read_topics(show, empty) == (DAY, BOTH, [])


@pytest.mark.parametrize("data", ["", "{}", "[]", '{"topics":[1]}', '{"topics":[{"title":"x"}', '{"topics":{}}'])
def test_damaged_data_is_a_value_error(show, data):
    with pytest.raises(ValueError, match="Test Night"):
        topics.read_topics(show, f"<!-- test-night-topics 2026-12-22 {data} -->" if data else "no data")
    with pytest.raises(ValueError):
        topics.read_topics(show, '<!-- test-night-topics 2026-99-99 {"topics":[]} -->')


@pytest.mark.parametrize("comment, expected", [
    ("/pick 2", (2, (), "")), (" /pick #3\r\n", (3, (), "")), ("/pick #3 focus on the manager", (3, (), "focus on the manager")),
    ("/pick 2 chinese", (2, ("zh",), "")), ("/pick 2 English: focus on the manager", (2, ("en",), "focus on the manager")),
    ("/pick 2 中文\nfocus on the manager", (2, ("zh",), "focus on the manager")), ("/pick 2 all", (2, BOTH, "")), ("/pick 2 双语", (2, BOTH, "")),
    ("/pick 2 allow a pause", (2, (), "allow a pause"))])
def test_parse_pick(show, comment, expected):
    assert topics.parse_pick(show, comment) == expected


@pytest.mark.parametrize("wrong", ["/wrong", "/pick 0", "/pick two", "pick 2", "nice one"])
def test_parse_pick_rejects_other_comments(show, wrong):
    with pytest.raises(ValueError):
        topics.parse_pick(show, wrong)


@pytest.fixture
def english(folder):
    toml = folder / "show.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace('languages = ["en", "zh"]', 'languages = ["en"]').replace("zh = ", "# "), encoding="utf-8")
    return settings.load(folder)


def test_a_show_with_one_language_reads_no_language_word(english, capsys):
    assert english.languages == ("en",) and topics.parse_pick(english, "/pick 2 all the rain") == (2, (), "all the rain")
    assert topics.language(english, "chinese", ("en",)) == ("en",) and capsys.readouterr().out == ""


def test_language_switch(show, capsys):
    assert [topics.language(show, word, BOTH) for word in ("", "English", "中文", "both")] == [BOTH, ("en",), ("zh",), BOTH]
    assert topics.language(show, "klingon", BOTH) == BOTH and "klingon" in capsys.readouterr().out


@pytest.mark.parametrize("text, expected", [("Strava's $80 “Year”", "strava-s-80-year"), ("!!!", "topic"), ("a" * 80, "a" * 60),
                                            ("one two three four five six seven eight nine ten eleven twelve", "one-two-three-four-five-six-seven-eight-nine-ten-eleven")])
def test_slug_cuts_at_a_word(text, expected):
    assert topics.slug(text) == expected and len(expected) <= 60


# ---------------------------------------------------------------- the same news again

TOLD = {"day": "2026-12-21", "title": "The -- Loud --> Kettle", "logline": "A kettle sings.", "news": ["A kettle <whistles>"]}


def about(show, day="2026-12-21", **changes):
    told = TOLD | changes
    return topics.about(show, dt.date.fromisoformat(day), {"sources": [{"title": title} for title in told["news"]]}, {"title": told["title"], "logline": told["logline"]})


def test_about_writes_an_escaped_data_line(show):
    line = about(show, news=[f"News --> {n}\n-- two" for n in range(9)])
    start = "<!-- test-night-about 2026-12-21 "
    assert line.startswith(start) and line.endswith(" -->") and "\n" not in line
    raw = line.removeprefix(start).removesuffix(" -->")
    data = json.loads(raw)
    assert list(data) == ["title", "logline", "news"] and data["title"] == TOLD["title"] and "--" not in raw
    assert data["news"] == [f"News --> {n} -- two" for n in range(6)]


def test_recent_keeps_today_and_yesterday_once_and_ignores_others(show):
    today, yesterday = about(show, "2026-12-22", title="Today"), about(show)
    lines = ["Merge it.", "<!-- test-night-story 2026-12-21 test:1 -->", today, today, yesterday, about(show, "2026-12-20", title="Long ago"), about(show, "2026-12-23", title="Later"),
             yesterday.replace("test-night", "other"), "<!-- test-night-about 2026-12-21 {broken -->"]
    for end in ("\n", "\r\n"):
        assert topics.recent(show, end.join(lines), DAY) == [TOLD | {"day": "2026-12-22", "title": "Today"}, TOLD]
    assert topics.recent(show, "", DAY) == [] and topics.made(show, "\n".join(lines)) == ["2026-12-21 test:1"]


@pytest.mark.parametrize("data", ["[1]", "{}", '{"title":[1],"logline":"","news":[]}', '{"title":"x","logline":"","news":"x"}', '{"title":"x","logline":"","news":[1]}'])
def test_recent_leaves_out_damaged_data(show, data):
    assert topics.recent(show, f"<!-- test-night-about 2026-12-21 {data} -->", DAY) == []


def test_about_uses_titles_not_source_text(show):
    line = topics.about(show, DAY, {"sources": [{"title": "Safe", "text": ["SECRET ARTICLE TEXT"]}]}, {"title": "T", "logline": "L"})
    assert "Safe" in line and "SECRET ARTICLE TEXT" not in line


@pytest.fixture
def ask(show, monkeypatch):
    """The list's order after the question about 3 stories, or as many as wanted, and the prompts. An answer may be an error."""
    def run(answer, stories=3, made=(), episodes=(TOLD,)):
        prompts, items = [], [item(n, title=f"Item {n}", text=[f"start{n} " + "word " * 58 + "last", "TOO_FAR " * 40]) for n in range(1, 6)]

        def chat(prompt, name):
            prompts.append((prompt, name))
            if isinstance(answer, Exception):
                raise answer
            return answer
        monkeypatch.setattr(llm, "available", lambda: True)
        monkeypatch.setattr(llm, "chat_json", chat)
        return topics.repeats_last(show, [topics.story([n], items, f"Story {n}", {"why": f"why{n}"}) for n in range(1, stories + 1)], items, list(made), list(episodes)), prompts
    return run


def titles(stories):
    return [(one["title"], one.get("repeats")) for one in stories]


def test_repeats_last_asks_the_model_once_with_the_rules_and_samples(show, ask):
    ((prompt, name),) = ask({"same": []}, stories=2)[1]
    assert name == show.text_model and prompt.startswith("Find repeats\n")
    for words in ("another\noutlet tells it", "analysis or a review", "NOT the same news when something new happened, even to the same club, person, company or product", "unclear, it is not a repeat",
                  "A kettle sings.", "A kettle <whistles>", '"n": 2', "Story 2", "why2", "Item 2", "start2", "last"):
        assert words in prompt, words
    assert "TOO_FAR" not in prompt and "Item 3" not in prompt


def test_repeats_last_marks_and_puts_repeats_last(ask):
    stories, _ = ask({"same": [{"n": 1, "episode": 1}]})
    assert titles(stories) == [("Story 2", None), ("Story 3", None), ("Story 1", TOLD["title"])] and "repeats" not in stories[0]


def test_model_call_is_under_a_private_find_repeats_span(show, noted):
    items = [item(n) for n in (1, 2)]
    stories = [topics.story([n], items, f"Story {n}", {}) for n in (1, 2)]
    find, call = noted({"same": [{"n": 1, "episode": 1}]}, lambda: topics.repeats_last(show, stories, items, [], [TOLD]))
    assert (find.name, find.private, call.parent_id, call.call.prompt, call.call.answer) == ("Find repeats", topics.ARTICLES, find.span_id, "", {"same": [{"n": 1, "episode": 1}]})


def test_new_news_rule_is_recorded_for_a_repeat(show, noted):
    items = [item(n) for n in (1, 2)]
    stories = [topics.story([n], items, f"Story {n}", {}) for n in (1, 2)]
    find, _ = noted({"same": [{"n": 1, "episode": 1}, {"n": 7, "episode": 1}]}, lambda: topics.repeats_last(show, stories, items, [], [TOLD]))
    (rule,) = find.rules
    assert (rule.name, rule.passed) == ("new news", False) and "Story 1" in rule.found and TOLD["title"] in rule.found


def test_repeats_last_ignores_invalid_model_entries(ask):
    wrong = [1, None, {"n": 1}, {"n": 9, "episode": 1}, {"n": 0, "episode": 1}, {"n": 1, "episode": 2}, {"n": "1", "episode": 1}, {"n": True, "episode": 1}, {"n": [1], "episode": 1}]
    assert titles(ask({"same": [*wrong, {"n": 2, "episode": 1}]})[0]) == [("Story 1", None), ("Story 3", None), ("Story 2", TOLD["title"])]


@pytest.mark.parametrize("answer", [{"same": "bad"}, {"same": []}, {}, [], [{"n": 1, "episode": 1}]])
def test_repeats_last_keeps_the_list_on_nonsense(ask, answer):
    assert titles(ask(answer)[0]) == [("Story 1", None), ("Story 2", None), ("Story 3", None)]


def test_repeats_last_keeps_the_list_when_the_model_fails(ask, capsys):
    stories, _ = ask(RuntimeError("SECRET"))
    out = "".join(capsys.readouterr())
    assert titles(stories) == [("Story 1", None), ("Story 2", None), ("Story 3", None)] and out.count("::warning") == 1 and "RuntimeError" in out and "SECRET" not in out


def test_repeats_last_asks_nothing_without_episodes_or_model(show, ask, monkeypatch):
    assert ask({}, episodes=())[1] == [] == ask({}, stories=0)[1]
    one = [story(1)]
    monkeypatch.setattr(llm, "available", lambda: False)
    monkeypatch.setattr(llm, "chat_json", lambda prompt, name: pytest.fail("asked"))
    assert topics.repeats_last(show, one, [item(1)], [], [TOLD]) is one


def test_repeats_last_keeps_arrange_first_story_and_drops_added(show, ask, monkeypatch):
    def arrange(stories, items, made):   # story 3 first, one of its own, and story 2 lost; as copies, which a show may make
        assert made == ["a marker"] and len(stories) == 3
        return [dict(stories[2]), topics.story([5], items), dict(stories[0])]
    monkeypatch.setattr(show.module("sources"), "arrange", arrange)
    assert titles(ask({"same": [{"n": 4, "episode": 1}]}, stories=4, made=["a marker"])[0]) == [("Story 3", None), ("Story 1", None), ("Story 2", None), ("Story 4", TOLD["title"])]


def test_all_repeats_keep_order_and_warn(show, ask, monkeypatch, capsys):
    monkeypatch.setattr(show.module("sources"), "arrange", lambda *_: pytest.fail("arranged"))
    stories, _ = ask({"same": [{"n": n, "episode": 1} for n in (2, 1)]}, stories=2)
    assert titles(stories) == [("Story 1", TOLD["title"]), ("Story 2", TOLD["title"])] and "".join(capsys.readouterr()).count("::warning") == 1
    body = topics.markdown(show, DAY, stories, BOTH)
    assert body.count("so it comes after new stories. Reply /pick ") == 2 and "so it is not made today" not in body and "Reply /pick 1 to" in body


def test_repeat_note_and_pick_on_a_mixed_issue(show, ask):
    stories, _ = ask({"same": [{"n": 1, "episode": 1}]}, episodes=[TOLD | {"title": "The *Loud* --> @kettle"}])
    body = topics.markdown(show, DAY, stories, BOTH)
    note = "*The same news as the last episode, The \\*Loud\\* --&gt; @\u200bkettle, so it is not made today. Reply /pick 3 to make it anyway.*"
    assert f"### 3. Story 1\n\n{note}\n" in body and body.count("The same news as") == 1 and body.count("-->") == 1 and "TOO_FAR" not in body
    assert topics.read_topics(show, body)[2] == stories
    picked = topics.pick(show, body, 3)
    assert picked["topic"]["title"] == "Story 1" and picked["topic"]["repeats"] == "The *Loud* --> @kettle" and picked["number"] == 3


# ---------------------------------------------------------------- the commands

def test_find_leaves_out_what_was_made(folder, silent, tmp_path, capsys):
    done = tmp_path / "done.txt"
    done.write_text("<!-- test-night-story 2026-12-21 test:3 -->", encoding="utf-8")
    assert main(["find", "--show", str(folder), "--out-dir", str(tmp_path / "out"), "--done", str(done), "--language", "chinese", "--date", "2026-12-22"]) == 0
    day, languages, stories = topics.read_topics(settings.load(folder), (tmp_path / "out/topics.md").read_text(encoding="utf-8"))
    assert (day, languages, [one["title"] for one in stories]) == (DAY, ("zh",), ["A Chair Goes on Holiday", "A Kettle Learns to Whistle"])
    done.write_text("<!-- test-night-story 2026-12-21 test:1 test:2 test:3 -->", encoding="utf-8")
    assert main(["find", "--show", str(folder), "--out-dir", str(tmp_path / "out"), "--done", str(done)]) == 0
    assert "No story today" in (tmp_path / "out/topics.md").read_text(encoding="utf-8")


def test_find_moves_repeats_and_says_so(folder, tmp_path, monkeypatch, capsys):
    done, page = tmp_path / "done.txt", tmp_path / "page.md"
    done.write_text(about(settings.load(folder), title="Yesterday") + "\n<!-- test-night-story 2026-12-21 test:9 -->", encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(page))
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "chat_json", lambda prompt, name: {"same": [{"n": 1, "episode": 1}]} if prompt.startswith("Find repeats") else {"stories": [story(1), story(2), story(3)]})

    def find(day):
        assert main(["find", "--show", str(folder), "--out-dir", str(tmp_path), "--done", str(done), "--date", day]) == 0
        return titles(topics.read_topics(settings.load(folder), (tmp_path / "topics.md").read_text(encoding="utf-8"))[2])
    assert find("2026-12-22") == [("Story 2", None), ("Story 3", None), ("Story 1", "Yesterday")]
    assert page.read_text(encoding="utf-8") == "- Story 1 moved after new stories: the same news as the last episode, Yesterday.\n"
    assert find("2026-12-23") == [("Story 1", None), ("Story 2", None), ("Story 3", None)]   # two days later it may come first


@pytest.fixture
def issue(folder, silent, tmp_path):
    main(["find", "--show", str(folder), "--out-dir", str(tmp_path), "--done", str(tmp_path / "none.txt"), "--date", "2026-12-22"])
    path = tmp_path / "topics.md"
    path.write_text(path.read_text(encoding="utf-8").replace('"key":"test:2"', '"key":"test:2","text":["pasted by hand"]'), encoding="utf-8")

    def pick(*args):
        code = main(["pick", "--show", str(folder), "--body-file", str(path), *args, "--out", str(tmp_path / "topic.json")])
        return code, json.loads((tmp_path / "topic.json").read_text(encoding="utf-8")) if code == 0 else None
    return pick


def test_pick_from_a_reply_and_from_the_form_say_the_same(issue):
    code, picked = issue("--comment", "/pick 2 chinese focus on the legs")
    assert code == 0 and (picked["episode"], picked["day"], picked["number"]) == ("2026-12-22-a-chair-goes-on-holiday", "2026-12-22", 2)
    assert picked["languages"] == ["zh"] and picked["note"] == "focus on the legs" and "pasted by hand" not in json.dumps(picked)
    assert picked["topic"]["sources"][0]["key"] == "test:2"
    assert issue("--pick", "2", "--language", "chinese", "--note", " focus on\nthe legs ") == (code, picked)
    assert issue("--comment", "/pick 1")[1]["languages"] == ["en", "zh"] and "note" not in issue("--pick", "1")[1]


@pytest.mark.parametrize("args", [("--pick", "0"), ("--pick", "9"), ("--comment", "/pick 9"), ("--comment", "hello")])
def test_a_wrong_pick_is_an_error_not_a_traceback(issue, args, capsys):
    assert issue(*args)[0] == 2 and capsys.readouterr().err.startswith("error: ")


def test_find_counts_the_stories_and_takes_the_shows_language(folder, silent, tmp_path, monkeypatch):
    def find(*more):
        output.write_text("", encoding="utf-8")
        assert main(["find", "--show", str(folder), "--out-dir", str(tmp_path), "--done", str(done), *more]) == 0
        return output.read_text(encoding="utf-8").splitlines()[1], topics.read_topics(settings.load(folder), (tmp_path / "topics.md").read_text(encoding="utf-8"))[1]
    done, output = tmp_path / "done.txt", tmp_path / "output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("TEST_NIGHT_LANGUAGE", "chinese")
    done.write_text("", encoding="utf-8")
    assert find("--language=") == ("3", ("zh",)) and find("--language=english") == ("3", ("en",))
    done.write_text("<!-- test-night-story 2026-12-21 test:1 test:2 test:3 -->", encoding="utf-8")
    assert find() == ("0", ("zh",))


def test_pick_says_what_is_being_made(issue, capsys):
    capsys.readouterr()
    issue("--comment", "/pick 2 focus on @someone's <b>legs</b>")
    assert capsys.readouterr().out == "Making story 2, **A Chair Goes on Holiday**, in English and Chinese, with the note “focus on @\u200bsomeone's &lt;b&gt;legs&lt;/b&gt;”\n"
    issue("--pick", "1", "--language", "english")
    assert capsys.readouterr().out == "Making story 1, **The Lift Wants a Word**, in English\n"
