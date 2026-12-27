"""The run's notes: spans in OpenTelemetry's shape, saved as files."""
from __future__ import annotations

import datetime as dt
import json
import re

import pytest
from test_scripts import valid

from vdlc_shows import report, trace
from vdlc_shows.__main__ import main
from vdlc_shows.record import Call, Notes, Rule, Run

RUN = "https://github.com/owner/studio/actions/runs/99"


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    monkeypatch.delenv("RUN_NOTES", raising=False)


@pytest.fixture
def notes(tmp_path, monkeypatch):
    """Notes are saved, and `notes("1-find")` reads a file of them."""
    monkeypatch.setenv("RUN_NOTES", str(tmp_path / "notes"))
    monkeypatch.setenv("RUN_URL", RUN)
    return lambda name: json.loads((tmp_path / "notes" / f"{name}.json").read_text(encoding="utf-8"))


def test_stage_writes_at_every_span_start_and_end(notes):
    """So a step that is stopped leaves what it had."""
    with trace.stage("find"):
        trace.note(items=12)
        with trace.span("child"):
            stage, child = notes("1-find")["spans"]
            assert (child["name"], child["status"], child["end_time"]) == ("child", "UNSET", None) and stage["attributes"] == {"items": 12}
    saved = notes("1-find")
    stage, child = saved["spans"]
    assert child["status"] == stage["status"] == "OK" and saved["run_url"] == RUN
    assert re.fullmatch("[0-9a-f]{32}", saved["trace_id"]) and stage["parent_id"] == saved["trace_id"][:16] and {stage["trace_id"], child["trace_id"]} == {saved["trace_id"]}


def test_a_span_knows_its_parent_its_times_and_how_it_ended(notes):
    with trace.stage("write"):
        with trace.span("Story 1", title="Kettle"):
            with trace.span("Try 1"):
                trace.failed("2 problem(s)")
            with trace.span("Try 2"):
                trace.event("say", "passed")
    stage, story, first, second = notes("2-write")["spans"]
    assert [one["name"] for one in (stage, story, first, second)] == ["Write the script", "Story 1", "Try 1", "Try 2"]
    assert (story["parent_id"], first["parent_id"], second["parent_id"]) == (stage["span_id"], story["span_id"], story["span_id"])
    assert [one["status"] for one in (stage, story, first, second)] == ["OK", "OK", "ERROR", "OK"] and first["description"] == "2 problem(s)" and story["attributes"] == {"title": "Kettle"}
    (event,) = second["events"]
    assert event["name"] == "say" and event["attributes"] == {"text": "passed"}
    times = [dt.datetime.fromisoformat(text) for text in (stage["start_time"], first["start_time"], first["end_time"], event["timestamp"], stage["end_time"])]
    assert times == sorted(times) and all(time.utcoffset() == dt.timedelta(0) for time in times)


def test_same_run_url_gives_the_same_trace_id_and_nests_children(notes, monkeypatch):
    """The jobs of a run agree without a word between them."""
    with trace.stage("find"), trace.span("inner"):
        pass
    with trace.stage("book", "episodes/2026-12-27"):
        pass
    find, book = notes("1-find"), notes("5-book-2026-12-27")
    assert find["trace_id"] == book["trace_id"] and re.fullmatch("[0-9a-f]{32}", find["trace_id"]) and find["spans"][1]["parent_id"] == find["spans"][0]["span_id"]
    assert find["spans"][0]["parent_id"] == book["spans"][0]["parent_id"] and find["spans"][0]["span_id"] != book["spans"][0]["span_id"]
    monkeypatch.setenv("RUN_URL", RUN + "0")
    assert trace.trace_id() != find["trace_id"]


def test_error_marks_span_and_command_error(notes):
    with pytest.raises(ZeroDivisionError), trace.stage("find"), trace.span("child"):
        1 / 0
    assert [(one["status"], one["description"]) for one in notes("1-find")["spans"]] == [("ERROR", "ZeroDivisionError")] * 2


@pytest.mark.parametrize("code, problem, expected", [(2, "no usable news", ("ERROR", "no usable news")), (1, None, ("ERROR", "it ended with 1")), (0, "a story that gave way to the next", ("OK", ""))])
def test_problem_output_marks_command_error(notes, code, problem, expected):
    """The exit code decides: `write` names a problem for each story that fails, also when a later one passes."""
    report.output("problem", "of an earlier command")
    with trace.stage("find"):
        if problem:
            report.output("problem", problem)
        trace.ended(code)
    (stage,) = notes("1-find")["spans"]
    assert (stage["status"], stage["description"]) == expected


def test_without_run_notes_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with trace.stage("find"), trace.span("child") as one:
        trace.note(any="value")
    assert one.attributes == {"any": "value"} and list(tmp_path.iterdir()) == [] and capsys.readouterr().out == ""


def test_unwritable_notes_folder_warns_once(tmp_path, monkeypatch, capsys):
    (tmp_path / "not-a-folder").write_text("a file")
    monkeypatch.setenv("RUN_NOTES", str(tmp_path / "not-a-folder"))
    with trace.stage("find"), trace.span("child"):
        pass
    out = capsys.readouterr().out
    assert out.count("::warning") == 1 and "the run goes on" in out


def test_secret_values_are_redacted(notes, tmp_path, monkeypatch):
    for name, value in {"SOME_TOKEN": "supersecretvalue", "MAIL_TO": "person@example.test", "SHORT_KEY": "short", "ODD_PASSWORD": 'odd"password\n', "KEYBOARD": "not a secret"}.items():
        monkeypatch.setenv(name, value)
    with trace.stage("find"):
        trace.note(label="supersecretvalue person@example.test short", many=["is supersecretvalue", "not a secret"], json=json.dumps({"a": 'odd"password'}))
        trace.event("event", "supersecretvalue")
        trace.failed("supersecretvalue")
    text = (tmp_path / "notes/1-find.json").read_text(encoding="utf-8")
    assert not any(secret in text for secret in ("supersecretvalue", "person@example.test", "password"))
    (stage,) = notes("1-find")["spans"]
    assert stage["attributes"] == {"label": "*** *** short", "many": ["is ***", "not a secret"], "json": '{"a": "***"}'} and stage["description"] == stage["events"][0]["attributes"]["text"] == "***"


def test_report_say_and_warning_are_events(notes, capsys):
    with trace.stage("find"):
        report.say("hello")
        report.warning("careful", "text")
    assert [(one["name"], one["attributes"]) for one in notes("1-find")["spans"][0]["events"]] == [("say", {"text": "hello"}), ("warning", {"text": "careful: text"})]
    assert capsys.readouterr().out == "hello\n::warning title=careful::text\n"


def test_invalid_span_saves_minimal_and_warns_once(notes, capsys):
    """A wrong note costs the notes of its own step, and nothing else."""
    with trace.stage("find"):
        trace.note(items=12)
        with trace.span("child", private="why"):
            trace.note(good=1, bad=object())
            trace.event("say", "hello")
        with trace.span("other"):
            pass
    stage, child, other = notes("1-find")["spans"]
    assert set(child) == {"name", "trace_id", "span_id", "parent_id", "start_time", "end_time", "status"} and child["status"] == "OK" and child["end_time"]
    assert stage["attributes"] == {"items": 12} and set(other) == set(stage) > set(child)
    out = capsys.readouterr().out
    assert out.count("::warning") == 1 and "'child'" in out and "attributes.bad" in out
    assert [one.name for one in Notes.model_validate(notes("1-find"), strict=False).spans] == ["Find the stories", "child", "other"]   # what is saved can be read again


def test_private_story_becomes_public_when_marked(notes):
    with trace.stage("write"), trace.span("story", private="no episode yet") as story:
        story.call = Call(model="m", prompt="x", prompt_letters=1, prompt_sha256="f")
        with trace.span("later"):
            assert notes("2-write")["spans"][1]["call"]["prompt"] == ""
        story.private = ""
    assert notes("2-write")["spans"][1]["call"]["prompt"] == "x" and story.call.prompt == "x"


def test_private_non_json_answer_is_omitted(notes):
    """They may repeat it. An answer in JSON is the model's own work, and stays."""
    with trace.stage("find"), trace.span("Choose the stories", private="other articles"):
        for answer in ("The article says that", {"title": "Kettle"}):
            with trace.span("Ask the model") as one:
                one.call = Call(model="m", prompt="x", prompt_letters=1, prompt_sha256="f", answer=answer)
    assert [one["call"]["answer"] for one in notes("1-find")["spans"][2:]] == [None, {"title": "Kettle"}]


def test_note_and_event_do_nothing_without_a_span(notes, tmp_path):
    trace.note(a=1), trace.event("x", "y"), trace.failed("z")
    assert list(tmp_path.iterdir()) == []


def test_record_rule_without_a_span_does_nothing(notes, tmp_path):
    trace.record_rule(Rule(name="length", needed="120 seconds", found="96 seconds", passed=False, problems=["too short"]))
    assert list(tmp_path.iterdir()) == []


def test_each_command_of_an_episode_is_a_stage(notes, folder, tmp_path):
    assert main(["find", "--show", str(folder), "--out-dir", str(tmp_path / "out"), "--date", "2026-12-22"]) == 0
    (find,) = notes("1-find")["spans"]
    assert find["name"] == "Find the stories" and find["status"] == "OK" and find["attributes"] == {"items": 3, "stories": ["The Lift Wants a Word", "A Chair Goes on Holiday", "A Kettle Learns to Whistle"]}
    pick = ["pick", "--show", str(folder), "--body-file", str(tmp_path / "out/topics.md"), "--out", str(tmp_path / "topic.json"), "--comment"]
    assert main([*pick, "/pick 2 english focus on the price"]) == 0
    (picked,) = notes("2-pick")["spans"]
    assert picked["attributes"] == {"number": 2, "story": "A Chair Goes on Holiday", "languages": ["en"], "note": "focus on the price", "asked_by": "a reply on the issue"}
    assert main([*pick, "/pick 9"]) == 2
    (picked,) = notes("2-pick")["spans"]
    assert (picked["status"], picked["description"]) == ("ERROR", "pick must be between 1 and 3")
    assert main(["settings", "--show", str(folder)]) == 0 and sorted(path.name for path in (tmp_path / "notes").glob("*.json")) == ["1-find.json", "2-pick.json"]


def test_short_version_is_saved_beside_each_notes_file(notes, tmp_path):
    short = tmp_path / "notes/3-voice-2026-12-22-kettle-zh.md"
    with trace.stage("voice", "episodes/2026-12-22-kettle-zh"):
        assert short.read_text(encoding="utf-8") == "- **Record the voice: Chinese**, stopped before its end\n"   # what is left when it is stopped now
    assert short.read_text(encoding="utf-8") == "- **Record the voice: Chinese**, 0:00\n"


def test_a_short_version_that_fails_costs_one_warning(notes, monkeypatch, capsys):
    monkeypatch.setattr("vdlc_shows.page.short_version", lambda notes: {}["no such step"])
    with trace.stage("voice", "episodes/kettle"), trace.span("child"):
        pass
    out = capsys.readouterr().out
    assert out.count("::warning") == 1 and "no short version of 3-voice-kettle.json (KeyError" in out and len(notes("3-voice-kettle")["spans"]) == 2


def test_join_reads_notes_and_builds_episode_span(notes, tmp_path):
    with trace.stage("find"):
        with trace.span("Choose the stories"):
            pass
    with trace.stage("voice", "episodes/kettle"):
        trace.failed("no model")
    one = trace.join(tmp_path / "notes", "Test Night", "2026-12-22-kettle")
    whole, find, choose, voice = one.spans
    assert [each.name for each in one.spans] == ["Episode", "Find the stories", "Choose the stories", "Record the voice"]
    assert whole.parent_id is None and whole.span_id == find.parent_id == voice.parent_id and choose.parent_id == find.span_id and {each.trace_id for each in one.spans} == {one.trace_id}
    assert (whole.start_time, whole.end_time, whole.status) == (find.start_time, voice.end_time, "OK")
    assert (one.version, one.show, one.episode, one.run_url, one.missing) == (1, "Test Night", "2026-12-22-kettle", RUN, [])
    assert Run.model_validate_json(one.model_dump_json(exclude_unset=True)) == one


def test_join_missing_file_warns_once_and_keeps_readable(notes, tmp_path, monkeypatch, capsys):
    with trace.stage("find"):
        pass
    monkeypatch.setenv("RUN_URL", RUN + "8")
    with trace.stage("film", "episodes/kettle"):
        pass
    monkeypatch.setenv("RUN_URL", RUN)
    (tmp_path / "notes/2-write.json").write_text('{"trace_id": "', encoding="utf-8")
    (tmp_path / "notes/3-voice.json").write_text('{"trace_id": "' + "a" * 32 + '", "run_url": "", "spans": [{}]}', encoding="utf-8")
    one = trace.join(tmp_path / "notes", "Test Night", "kettle")
    assert one.missing == ["2-write.json", "3-voice.json", "4-film-kettle.json"] and [each.name for each in one.spans] == ["Episode", "Find the stories"]
    out = capsys.readouterr().out
    assert "4-film-kettle.json is left out: it is from another run" in out and "3-voice.json is left out: spans.0.name: Field required" in out


def test_a_file_that_is_no_json_is_named_without_a_field(notes, tmp_path, capsys):
    with trace.stage("find"):
        pass
    (tmp_path / "notes/2-pick.json").write_text("broken", encoding="utf-8")
    assert trace.join(tmp_path / "notes", "Test Night", "kettle").missing == ["2-pick.json"] and "2-pick.json is left out: Invalid JSON" in capsys.readouterr().out


def test_episode_attribute_is_the_folder_name(notes):
    with trace.stage("voice", "somewhere/episodes/2026-12-22-kettle"):
        trace.note(seconds=9)
    assert notes("3-voice-2026-12-22-kettle")["spans"][0]["attributes"] == {"episode": "2026-12-22-kettle", "seconds": 9}


def test_trace_command_writes_run_and_page(notes, tmp_path, folder, capsys):
    """Beside the first script. A page that can't be made ends the command, and the workflow goes on without it."""
    with trace.stage("find"):
        pass
    book = tmp_path / "episodes/kettle"
    book.mkdir(parents=True)
    (book / "script.json").write_text(json.dumps(valid()), encoding="utf-8")
    (book / "facts.json").write_text(json.dumps({"sections": []}), encoding="utf-8")
    made = tmp_path / "made.json"
    made.write_text(json.dumps({"episode": "kettle", "books": [{"language": "en", "folder": str(book)}]}), encoding="utf-8")
    command = ["trace", "--show", str(folder), "--made", str(made), "--notes", str(tmp_path / "notes")]
    assert main(command) == 0
    run = Run.model_validate_json((book / "run.json").read_text(encoding="utf-8"))
    assert (run.show, run.episode, [one.name for one in run.spans]) == ("Test Night", "kettle", ["Episode", "Find the stories"])
    assert (book / "how-it-was-made.md").read_text(encoding="utf-8").startswith("# How this episode was made\n")
    made.write_text(made.read_text(encoding="utf-8").replace(str(book), str(tmp_path / "no-such-folder")), encoding="utf-8")
    assert main(command) == 2 and "error: " in capsys.readouterr().err


def test_without_any_notes_there_is_no_trace(tmp_path):
    with pytest.raises(ValueError, match="no notes of this run"):
        trace.join(tmp_path, "Test Night", "kettle")


def test_a_step_that_was_stopped_ends_the_episode_where_it_began(notes, tmp_path):
    with trace.stage("film", "episodes/kettle"):
        saved = notes("4-film-kettle")
    (tmp_path / "notes/4-film-kettle.json").write_text(json.dumps(saved), encoding="utf-8")   # as it was before its end
    whole, film = trace.join(tmp_path / "notes", "Test Night", "kettle").spans
    assert film.end_time is None and whole.end_time == film.start_time
