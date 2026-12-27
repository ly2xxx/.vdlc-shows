"""The staged workflow and its two actions, read as they stand: names, conditions, permissions, secrets, time limits and pins. test_rehearsal.py runs them."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from actions import load

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / ".github/workflows/vdlc-github-show.yml"
FLOW, TEXT = load(FILE), FILE.read_text(encoding="utf-8")
JOBS = FLOW["jobs"]
ACTIONS = {name: load(ROOT / f".github/actions/{name}/action.yml") for name in ("prepare", "say-why")}
LANGUAGES = ("voice", "film", "book")
TRACES = ("work-trace-find", "work-trace-write", *(f"work-trace-{id}-…" for id in LANGUAGES))
PINS = {"actions/checkout": "11d5960a326750d5838078e36cf38b85af677262 # v4.4.0", "actions/setup-python": "a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0",
        "actions/cache": "0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0", "actions/upload-artifact": "ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2",
        "actions/download-artifact": "d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0"}


def steps():
    return [(id, step) for id, job in JOBS.items() for step in job["steps"]] + [(name, step) for name, action in ACTIONS.items() for step in action["runs"]["steps"]]


def test_one_job_for_each_stage_with_a_plain_name():
    each = " (${{ matrix.book.label }})"
    assert [job["name"] for job in JOBS.values()] == ["1 · Find the stories", "2 · Write the script", "3 · Record the voice" + each, "4 · Film the video" + each, "5 · Make the script book" + each,
                                                     "6 · Open the pull request", "Report what went wrong"]
    assert list(JOBS) == ["find", "write", *LANGUAGES, "publish", "report"] and all(step.get("name") for _, step in steps())


def test_only_another_workflow_starts_it():
    call = FLOW["on"]["workflow_call"]
    assert set(FLOW["on"]) == {"workflow_call"} and list(call["inputs"]) == ["show", "language", "issue", "pick", "note"] and all(one["type"] == "string" for one in call["inputs"].values())
    assert [name for name, one in call["inputs"].items() if one.get("required")] == ["show"]
    assert {name: one["required"] for name, one in call["secrets"].items()} == {"OLLAMA_API_KEY": True, "MAIL_USERNAME": False, "MAIL_PASSWORD": False, "MAIL_TO": False, "MAIL_SERVER": False}


def test_the_languages_go_on_their_own():
    for id in LANGUAGES:
        assert JOBS[id]["strategy"] == {"fail-fast": False, "matrix": {"book": "${{ fromJSON(needs.write.outputs.books) }}"}} and "outputs" not in JOBS[id]
    assert JOBS["film"]["needs"] == JOBS["book"]["needs"] == ["write", "voice"]   # so the book is made while the video films


def test_no_job_waits_for_a_success_it_does_not_need():
    """A job without a status function in its condition is skipped as soon as any job before it was skipped or failed."""
    assert all("!cancelled()" in job["if"] for id, job in JOBS.items() if id != "find")
    assert all(JOBS[id]["if"] == "${{ !cancelled() && needs.write.result == 'success' }}" for id in (*LANGUAGES, "publish"))
    assert set(JOBS["report"]["needs"]) == set(JOBS) - {"report"}


def test_each_job_has_only_the_permissions_it_needs():
    read = {"contents": "read"}
    assert FLOW["permissions"] == read and {id: job["permissions"] for id, job in JOBS.items()} == {
        "find": read | {"issues": "write", "pull-requests": "read"}, "write": read | {"issues": "write"}, "voice": read, "film": read, "book": read,
        "publish": {"contents": "write", "issues": "write", "pull-requests": "write"}, "report": {"issues": "write"}}
    kept = [id for id, step in steps() if step.get("uses", "").startswith("actions/checkout@") and step.get("with", {}).get("persist-credentials") is not False]
    assert kept == ["publish"]   # the one that pushes


def test_everything_that_can_hang_has_a_time_limit():
    assert all(5 <= job["timeout-minutes"] <= 95 for job in JOBS.values())
    for id, name in {"write": "Write the script", "voice": "Record the voice", "film": "Film the video", "book": "Make the book"}.items():   # a step's limit fails it, with a reason to report
        step = next(step for step in JOBS[id]["steps"] if step["name"] == name)
        assert step["timeout-minutes"] < JOBS[id]["timeout-minutes"]
    script = next(step["run"] for _, step in steps() if step["name"] == "Install ffmpeg and the fonts")
    assert "for try in 1 2 3" in script and "timeout -k 5 60 apt-get update" in script and "timeout -k 5 120 apt-get install" in script and script.rstrip().endswith("exit 1")
    assert [name for id, job in JOBS.items() for step in job["steps"] if step.get("with", {}).get("tools") == "true" for name in [id]] == ["film", "book"]


def test_secrets_reach_only_the_steps_that_use_them():
    using = {}
    for _, step in steps():
        for secret in re.findall(r"secrets\.(\w+)", str(step)):
            using.setdefault(secret, set()).add(step["name"])
    mail = {"Email the stories", "Email the episode"}
    asks = mail - {"Email the episode"} | {"Show what was made"}   # whether they are there, never what they say
    assert using == {"OLLAMA_API_KEY": {"Find the day's stories", "Write the script"}, "MAIL_SERVER": mail, **{name: mail | asks for name in ("MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO")}}
    shown = next(step for step in JOBS["publish"]["steps"] if step["name"] == "Show what was made")["env"]
    assert shown["HAS_MAIL"] == "${{ secrets.MAIL_USERNAME != '' && secrets.MAIL_PASSWORD != '' && secrets.MAIL_TO != '' }}" and "secrets." not in str(shown | {"HAS_MAIL": ""})
    assert TEXT.count("secrets.") == sum(len(re.findall(r"secrets\.", str(step))) for _, step in steps()) and "secrets: inherit" not in TEXT


def test_no_outside_text_stands_inside_a_script():
    """An expression is put into the script before the shell reads it, so a comment or a title could run as code."""
    scripts = [step["run"] for _, step in steps() if "run" in step]
    assert len(scripts) > 20 and not any("${{" in script for script in scripts)


def test_actions_are_pinned_to_commits():
    text = TEXT + "".join((ROOT / f".github/actions/{name}/action.yml").read_text(encoding="utf-8") for name in ACTIONS)
    used = [name for name in re.findall(r"uses: (.*)", text) if not name.startswith("./.vdlc-engine/.github/actions/")]
    assert len(used) > 20 and {tuple(name.split("@", 1)) for name in used} == set(PINS.items())


def test_the_engine_is_the_one_of_this_file():
    engines = [step["with"] for _, step in steps() if step["name"].startswith("Get the engine")]
    assert engines == [{"repository": "${{ job.workflow_repository }}", "ref": "${{ job.workflow_sha }}", "path": ".vdlc-engine", "persist-credentials": False}] * 6
    assert "workflow_(repository|sha)" in (ROOT / ".github/actionlint.yaml").read_text(encoding="utf-8")


def test_artifacts_can_be_made_again_and_do_not_stay():
    """With `overwrite`, a job that is run again can put its own back."""
    kept = {step["with"]["name"].split("${{")[0] + ("…" if "${{" in step["with"]["name"] else "") if step["with"]["retention-days"] == 1 else step["name"]: step["with"]
            for _, step in steps() if step.get("uses", "").startswith("actions/upload-artifact@")}
    assert set(kept) == {"work-script", "work-voice-…", "work-film-…", "work-book-…", "work-problem-…", *TRACES, "Keep the video to download", "Keep the Short to download", "Keep the book to download"}
    assert all(one.get("if-no-files-found") == "error" for name, one in kept.items() if name not in ("work-problem-…", *TRACES))   # nothing goes missing in silence
    assert all(one["overwrite"] is True and one["retention-days"] == (30 if name.startswith("Keep") else 1) for name, one in kept.items())


@pytest.mark.parametrize("id", ["find", "write", *LANGUAGES, "publish"])
def test_every_stage_says_why_it_failed(id):
    last = JOBS[id]["steps"][-1]
    number = {"find": 1, "write": 2, "voice": 3, "film": 4, "book": 5, "publish": 6}[id]
    assert last["uses"] == "./.vdlc-engine/.github/actions/say-why" and last["if"] == "failure()" and last["with"]["stage"] == JOBS[id]["name"]
    assert last["with"]["key"] == f"{number}-{id}" + ("-${{ matrix.book.language }}" if id in LANGUAGES else "")
    ids = {step.get("id") for step in JOBS[id]["steps"]}
    assert set(re.findall(r"steps\.(\w+)\.outputs\.problem", last["with"]["problem"])) <= ids


def test_run_notes_is_set_in_every_stage_job():
    assert FLOW["env"]["RUN_NOTES"] == "hand-notes/run-notes" and not any("RUN_NOTES" in (one.get("env") or {}) for job in JOBS.values() for one in (job, *job["steps"]))


def test_each_stage_uploads_hand_notes_always_before_failure_step():
    """Also after a failure, and never in the way of the run."""
    for id in ("find", "write", *LANGUAGES):
        step = JOBS[id]["steps"][-2]
        assert (step["name"], step["if"], step["continue-on-error"]) == ("Hand the notes on", "always()", True)
        assert step["with"] == {"name": f"work-trace-{id}" + ("-${{ matrix.book.language }}" if id in LANGUAGES else ""), "path": "hand-notes", "if-no-files-found": "ignore", "retention-days": 1, "overwrite": True}
        assert JOBS[id]["steps"][-1]["name"] == "Say why it failed"


def test_notes_that_cannot_be_fetched_do_not_cost_the_reason():
    (step,) = [step for step in JOBS["report"]["steps"] if step["name"] == "Get the notes"]
    assert step["continue-on-error"] is True and step["with"]["pattern"] == "work-trace-*"


def test_publish_traces_before_report():
    names = [step["name"] for step in JOBS["publish"]["steps"]]
    assert names.index("Get everything that was made") < names.index("Write how it was made") < names.index("Open the pull request")


def test_every_output_that_is_read_is_there():
    for id, job in JOBS.items():
        ids = {step.get("id") for step in job["steps"]}
        assert set(re.findall(r"steps\.(\w+)\.", str(job))) <= ids, id
        for need, name in re.findall(r"needs\.(\w+)\.outputs\.(\w+)", str(job)):
            assert name in JOBS[need]["outputs"] and need in job["needs"], (id, need, name)


def test_the_run_reports_its_repository_from_find_and_write():
    """The first job reports a daily run; the second reports a picked story, when the first is skipped."""
    find, write = JOBS["find"]["steps"][0], JOBS["write"]["steps"][0]
    assert find["name"] == write["name"] == "Report the run"
    assert "if" not in find and write["if"] == "needs.find.result == 'skipped'"
    assert find["env"] == write["env"] == {"PING_URL": "https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping"}
    script = find["run"]
    assert script == write["run"] and script.count("curl ") == 1 and "--max-time 10" in script
    assert '{\\"repository\\":\\"$REPO\\",\\"product\\":\\"vdlc\\"}' in script
    assert "secrets." not in str(find) + str(write)
    assert [id for id, step in steps() if "PING_URL" in str(step)] == ["find", "write"]


def test_the_youtube_workflow_reports_nothing():
    youtube = (ROOT / ".github/workflows/vdlc-github-youtube.yml").read_text(encoding="utf-8")
    assert not any(word in youtube for word in ("PING_URL", "Report the run", "nsnarptbfsawlrojltts.supabase.co")) and "usage ping" not in youtube.lower()
