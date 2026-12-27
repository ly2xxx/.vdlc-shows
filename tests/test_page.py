"""How an episode was made, for a person to read: the page beside its script and the short version for a comment."""
from __future__ import annotations

import datetime as dt
import itertools
import json
import re

import pytest

from vdlc_shows import page
from vdlc_shows.record import Call, Evidence, Notes, Rule, Run, Span

ID, AT = "a" * 32, dt.datetime(2026, 12, 27, 4, 13, tzinfo=dt.timezone.utc)
SCRIPT = {"title": "The *Free* Printer", "segments": [{"lines": [{"text": "A printer is <b>free</b>."}, {"text": "Forty @people want it."}, {"text": "I have a chair."}]}]}
FACTS = {"sections": [{"title": "News", "lines": ["A printer costs nothing this week.", "x" * 400]}]}
BAD = "`````\n</details>\n# Not a heading\n@everyone <script>alert(1)</script>"   # what a site or a model may send


class Notebook:
    """Spans one after the other, a second each."""

    def __init__(self):
        self.count, self.spans = itertools.count(1), [Span(name="Episode", trace_id=ID, span_id=ID[:16], parent_id=None, start_time=AT, end_time=AT + dt.timedelta(minutes=9), status="OK")]

    def add(self, name, parent=None, seconds=1, wrong="", **more):
        n = next(self.count)
        start = AT + dt.timedelta(seconds=n)
        attributes = {key: more.pop(key) for key in list(more) if key not in Span.model_fields}
        one = Span(name=name, trace_id=ID, span_id=f"{n:016x}", parent_id=parent.span_id if parent else ID[:16], start_time=start, end_time=start + dt.timedelta(seconds=seconds) if seconds is not None else None,
                   status="ERROR" if wrong else "OK", description=wrong, attributes=attributes, **more)
        self.spans.append(one)
        return one

    def ask(self, parent, prompt, answer=None, letters=None, **more):
        call = Call(model="a-model", prompt=prompt, prompt_letters=letters or len(prompt), prompt_sha256="f" * 64, answer=answer, **{key: more.pop(key) for key in list(more) if key in Call.model_fields})
        return self.add("Ask the model", parent, call=call, **more)

    def run(self, **more):
        return Run(**{"trace_id": ID, "show": "Test Night", "episode": "printer", "run_url": "https://example.com/run", "missing": [], "spans": self.spans} | more)


@pytest.fixture
def books(tmp_path):
    for language, script in (("en", SCRIPT), ("zh", SCRIPT)):
        (tmp_path / language).mkdir()
        for name, content in (("script", script), ("facts", FACTS)):
            (tmp_path / language / f"{name}.json").write_text(json.dumps(content), encoding="utf-8")
    return [{"language": language, "folder": str(tmp_path / language)} for language in ("en", "zh")]


@pytest.fixture
def day():
    """A day with a story that failed, a refused try, a private question, evidence and a Short."""
    book = Notebook()
    find = book.add("Find the stories", items=40, stories=["Kettle * why", "Printer"])
    choose = book.add("Choose the stories", find, private="the question holds other articles", rules=[Rule(name="Enough facts", needed="60 words", found="A Lift: 12 words", passed=False, problems=["left out of the list"])])
    book.ask(choose, "", letters=9000, input_tokens=2000, output_tokens=300)
    book.add("Read the pick", number=1, story="Kettle", asked_by="the run", note="")
    write = book.add("Write the script", seconds=100)
    first = book.add("Story 1", write, title="Kettle", wrong="no script passed its checks", private="not an episode")
    book.ask(book.add("Try 1", first, language="en", wrong="the model did not answer (OSError)"), "", letters=50, wrong="OSError")
    second = book.add("Story 2", write, title="Printer", seconds=70)
    refused = book.add("Try 1", second, language="en", wrong="1 problem(s)", rules=[Rule(name="shape", needed="a title", found="8 segments", passed=True, problems=[]), Rule(name="numbers", needed="no other number", found="43", passed=False, problems=["number 43 is not in the facts"])])
    asked = book.ask(refused, f"Write a set. {BAD}", answer=SCRIPT | {"title": BAD}, input_tokens=1234, output_tokens=5)
    book.ask(book.add("Try 2", second, language="en", rules=[Rule(name="shape", needed="a title", found="8 segments", passed=True, problems=[])]), "Again: number 43.", answer=SCRIPT, continues=asked.span_id, letters=200)
    named = book.add("Name the facts", second, language="en", evidence=[Evidence(part=1, line=1, facts=[1, 2]), Evidence(part=1, line=2, facts=[])])
    book.ask(named, "Name the facts", answer={"lines": []})
    book.add("Name the facts", second, language="zh", wrong="TimeoutError")
    book.add("Choose the Short's clips", second, how="ranked by the model", clips=["part 1, lines 1 to 2: a twist"], rules=[Rule(name="fits the Short", needed="42 seconds", found="{}", passed=False, problems=["part 9: there are no such lines"])])
    book.add("Record the voice", episode="printer")
    book.add("Film the video", episode="printer-zh", seconds=None)
    return book


def part(text, title):
    return re.split(r"(?m)^## ", text.split(f"\n## {title}\n", 1)[1])[0]


def test_steps_have_names_and_times(day, books):
    text = page.page(day.run(), books)
    assert text.startswith("# How this episode was made\n\n**The \\*Free\\* Printer**, Test Night, 27 December 2026, 04:13 UTC, [the run](https://example.com/run).\n")
    assert re.findall(r"(?m)^## (.*)", text) == ["The steps", "Why this story", "The tries of the script", "Where each line comes from", "The Short", "What the model was asked", "What is left out"]
    steps = part(text, "The steps")
    assert "it took 9:00" in steps and "- **Write the script**, 1:40\n  - Story 1: Kettle, 0:01 – went wrong: no script passed its checks\n  - Story 2: Printer, 1:10\n" in steps
    assert "- **Film the video: Chinese**, stopped before its end\n" in steps


def test_story_choice_and_refused_rule(day, books):
    why = part(page.page(day.run(), books), "Why this story")
    assert "The sites had 40 news items." in why and "\n1. Kettle \\* why\n2. Printer\n" in why and "Picked by the run: story 1, **Kettle**.\n" in why
    assert "\n- A Lift: 12 words. Left out of the list: the rule *Enough facts* needs 60 words.\n- Story 1: Kettle: no script passed its checks.\n" in why


def test_tries_and_folded_refused_set(day, books):
    tries = part(page.page(day.run(), books), "The tries of the script")
    assert tries.index("### Story 1: Kettle") < tries.index("refused, the model did not answer (OSError).") < tries.index("### Story 2: Printer") < tries.index("- *numbers* needed no other number, found 43\n  - number 43 is not in the facts\n")
    assert "**Try 2: English**, 0:01: passed all 1 rules." in tries and "*shape*" not in tries and tries.count("The refused set") == 1
    assert "- *title*: \\`\\`\\`\\`\\` &lt;/details&gt; # Not a heading @\u200beveryone &lt;script&gt;" in tries.replace("\\#", "#")


def test_lines_without_facts_come_first_and_facts_show_start(day, books):
    lines = part(page.page(day.run(), books), "Where each line comes from")
    assert lines.index("**No fact was found for these lines. Read them first:**\n\n- “Forty @\u200bpeople want it.” (part 1, line 2)\n") < lines.index("The lines that have a fact: 1")
    assert "- “A printer is &lt;b&gt;free&lt;/b&gt;.” (part 1, line 1)\n  - fact 1, News: “A printer costs nothing this week.”\n  - fact 2, News: “" + "x" * 160 + "…”\n" in lines
    assert "### Chinese\n\nThe model named no line – went wrong: TimeoutError.\n" in lines and "not that it tells it fairly" in lines and "I have a chair" not in lines


def test_model_calls_have_time_tokens_and_safe_fence(day, books):
    asked = part(page.page(day.run(), books), "What the model was asked")
    assert "- Choose the stories: 0:01, 2,000 tokens read and 300 written. Its 9,000 letters are not shown.\n" in asked and "- Story 1, Try 1 (English): 0:01 – went wrong: OSError. Its 50 letters are not shown.\n" in asked
    assert "<summary>Story 2, Try 1 (English): 0:01, 1,234 tokens read and 5 written</summary>\n\nTo `a-model`, " in asked
    assert f"\n``````text\nWrite a set. {BAD}\n``````\n" in asked   # one backtick more than the longest row in it
    assert "It begins with the whole question of “Story 2, Try 1 (English)”, then:\n\n```text\nAgain: number 43.\n```\n" in asked
    assert "Its 14 letters" not in asked and "What the model was asked" not in asked


def test_private_non_json_answer_not_shown(day, books):
    """What a private question was answered in words is not in the notes; its story, tokens and rules are there without it."""
    day.ask(day.add("Find repeats", day.spans[1], private="other articles"), "", letters=77, answer=None)
    asked = part(page.page(day.run(), books), "What the model was asked")
    assert "- Find repeats: 0:01" in asked and "Its 77 letters are not shown.\n" in asked


def test_short_clips_and_why(day, books):
    assert "- part 1, lines 1 to 2: a twist\n- refused: part 9: there are no such lines\n" in part(page.page(day.run(), books), "The Short")


def test_omissions_and_missing_files(day, books):
    left = part(page.page(day.run(missing=["3-voice.json"]), books), "What is left out")
    assert "when the question holds other articles." in left and "when not an episode." in left and "- The notes in `3-voice.json`: they could not be read.\n" in left and "`***`" in left


def test_outside_text_stays_text(day, books):
    """Outside the fences nothing of it is a tag, a heading or a mention, and every fold is closed."""
    text = page.page(day.run(), books)
    outside = re.sub(r"(?ms)^(`{3,})text\n.*?\n\1$", "", text)
    assert "<script>" not in outside and "@everyone" not in outside and "\n# Not" not in outside
    assert outside.count("<details>") == outside.count("</details>") == 5 and set(re.findall(r"</?(\w+)", outside)) == {"details", "summary"}


def test_a_run_with_little_in_it_still_has_a_page(books):
    book = Notebook()
    book.add("Record the voice")
    text = page.page(book.run(run_url=""), books[:1])
    assert re.findall(r"(?m)^## (.*)", text) == ["The steps", "What is left out"] and "UTC.\n" in text


def test_short_version_has_no_prompts(day):
    text = page.short_version(Notes(trace_id=ID, run_url="", spans=day.spans[1:]))
    assert text.startswith("- **Find the stories**, 0:01\n  - Choose the stories, 0:01\n    - *Enough facts* needed 60 words, found A Lift: 12 words\n- **Read the pick**, 0:01\n- **Write the script**, 1:40\n")
    assert "    - Try 1: English, 0:01 – went wrong: 1 problem(s)\n      - *numbers* needed no other number, found 43\n    - Try 2: English, 0:01\n" in text
    assert text.count("Ask the model") == 1 and "      - Ask the model, 0:01 – went wrong: OSError\n" in text   # only the one without an answer
    assert not any(word in text for word in ("Write a set", "Name the facts\n\n", "chair", "Again"))


def test_short_version_is_limited(day):
    spans = day.spans[1:] * 60
    text = page.short_version(Notes(trace_id=ID, run_url="", spans=[one.model_copy(update={"description": "y" * 5000}) if one.status == "ERROR" else one for one in spans]))
    assert 11000 < len(text) <= 12000 and text.endswith("\n- … and more\n") and "y" * 160 + "…\n" in text and "y" * 161 not in text
