"""templates/show.yml, the workflow a show copies: when it runs, who may pick, and what it hands to the engine's workflow."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from actions import Expression, fill, load

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "templates/show.yml"
FLOW, TEXT = load(FILE), FILE.read_text(encoding="utf-8")
JOB = FLOW["jobs"]["show"]


def comment(body="/pick 2", who="OWNER", labels=("my-show-topics",), pull=None):
    return {"event_name": "issue_comment", "run_id": 99, "event": {"issue": {"number": 7, "pull_request": pull, "labels": {n: {"name": name} for n, name in enumerate(labels)}},
                                                                 "comment": {"body": body, "author_association": who}}}


@pytest.mark.parametrize("github, runs", [
    ({"event_name": "schedule", "event": {}}, True), ({"event_name": "workflow_dispatch", "event": {}}, True), (comment(), True), (comment(who="COLLABORATOR"), True), (comment(who="MEMBER"), True),
    (comment(who="CONTRIBUTOR"), False), (comment(who="NONE"), False), (comment("nice /pick 2"), False), (comment(labels=("bug",)), False), (comment(labels=()), False), (comment(pull={"url": "x"}), False)])
def test_who_can_start_it(github, runs):
    assert bool(Expression(JOB["if"], {"github": github}).value()) == runs


def test_it_runs_every_day_and_by_hand():
    assert set(FLOW["on"]) == {"schedule", "workflow_dispatch", "issue_comment"} and FLOW["on"]["issue_comment"] == {"types": ["created"]}
    assert list(FLOW["on"]["workflow_dispatch"]["inputs"]) == ["language", "issue", "pick", "note"]
    minute, hour, *rest = FLOW["on"]["schedule"][0]["cron"].split()
    assert int(minute) not in (0, 30) and 0 <= int(hour) < 24 and rest == ["*", "*", "*"]


@pytest.mark.parametrize("github, inputs, group", [
    ({"event_name": "schedule", "run_id": 99}, {}, "my-show-topics"), ({"event_name": "workflow_dispatch", "run_id": 99}, {"issue": ""}, "my-show-topics"),
    ({"event_name": "workflow_dispatch", "run_id": 99}, {"issue": "7"}, "my-show-99"), ({"event_name": "issue_comment", "run_id": 99}, {}, "my-show-99")])
def test_one_daily_run_at_a_time_and_each_pick_its_own(github, inputs, group):
    assert fill(FLOW["concurrency"]["group"], {"github": github, "inputs": inputs}) == group and FLOW["concurrency"]["cancel-in-progress"] is False


def test_it_calls_the_engine_at_one_commit_with_everything_it_takes():
    engine = load(ROOT / ".github/workflows/vdlc-github-show.yml")
    call = engine["on"]["workflow_call"]
    assert JOB["uses"] == "ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@COMMIT" and set(JOB["with"]) == set(call["inputs"])
    assert JOB["secrets"] == {name: f"${{{{ secrets.{name} }}}}" for name in call["secrets"]}
    assert all(JOB["with"][name] == f"${{{{ inputs.{name} }}}}" for name in call["inputs"] if name != "show")


def test_it_gives_what_the_stages_need_and_no_more():
    engine, order = load(ROOT / ".github/workflows/vdlc-github-show.yml"), ("read", "write")
    needed = {}
    for job in engine["jobs"].values():
        for what, how in job["permissions"].items():
            needed[what] = max(needed.get(what, "read"), how, key=order.index)
    assert JOB["permissions"] == needed and FLOW["permissions"] == {"contents": "read"}


def test_its_names_are_all_the_same_to_change():
    """The label is made from the show's prefix, so a copy with "my-show" replaced everywhere fits."""
    assert "'my-show-topics'" in JOB["if"] and JOB["with"]["show"] == "shows/my-show" and FLOW["name"] == JOB["name"] == "My Show"
    assert all(name in TEXT for name in ("MY_SHOW_MODEL", "MY_SHOW_LANGUAGE", "MY_SHOW_VOICE", "MY_SHOW_VOICE_ZH", "OLLAMA_API_KEY", "MAIL_USERNAME")) and not re.search(r"\$\{\{[^}]*\n", TEXT)
