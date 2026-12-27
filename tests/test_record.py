"""The shape of the notes: what fits, and which field is named when something doesn't."""
from __future__ import annotations

import copy
import datetime as dt
import json

import pytest
from pydantic import ValidationError

from vdlc_shows.record import Notes, Rule, Span, wrong

AT = "2026-12-27T04:13:22.830156Z"
CALL = {"model": "a-model", "prompt": "Write.", "prompt_letters": 6, "prompt_sha256": "f" * 64, "continues": None, "answer": {"title": "Kettle"}, "input_tokens": 12, "output_tokens": None, "requests": 1}
RULE = {"name": "length", "needed": "120 to 185 seconds", "found": 96.5, "passed": False, "problems": ["the set runs about 96 seconds"]}
SPAN = {"name": "Try 1", "trace_id": "a" * 32, "span_id": "b" * 16, "parent_id": "c" * 16, "start_time": AT, "end_time": None, "status": "ERROR", "description": "1 problem(s)", "private": "",
        "attributes": {"text": "x", "number": 1, "part": 1.5, "yes": True, "texts": ["x", "y"]}, "events": [{"name": "say", "timestamp": AT, "attributes": {"text": "hello"}}], "call": CALL, "rules": [RULE],
        "evidence": [{"part": 1, "line": 2, "facts": [3, 5]}]}


def read(**change):
    """A span as it is read from a file, with some of it changed; `...` takes a field away."""
    data = {name: value for name, value in (copy.deepcopy(SPAN) | change).items() if value is not ...}
    return Span.model_validate_json(json.dumps(data))


def test_models_round_trip():
    notes = Notes.model_validate_json(json.dumps({"trace_id": "a" * 32, "run_url": "", "spans": [SPAN]}))
    (span,) = notes.spans
    assert json.loads(notes.model_dump_json(indent=2))["spans"] == [SPAN] and Notes.model_validate_json(notes.model_dump_json()) == notes
    assert span.start_time == dt.datetime(2026, 12, 27, 4, 13, 22, 830156, dt.timezone.utc)   # text became a time, so times can be compared
    assert span.attributes["yes"] is True and type(span.attributes["number"]) is int and span.call.answer == {"title": "Kettle"}


def test_missing_field_raises_validation_error():
    with pytest.raises(ValidationError) as error:
        read(name=...)
    assert wrong(error.value) == "name: Field required"


def test_unknown_field_raises_validation_error():
    with pytest.raises(ValidationError) as error:
        read(extra=1)
    assert wrong(error.value) == "extra: Extra inputs are not permitted"


@pytest.mark.parametrize("change, said", [
    ({"attributes": {"bad": None}}, "attributes.bad."), ({"attributes": {"bad": [1]}}, "attributes.bad."), ({"status": "BAD"}, "status: Input should be 'UNSET', 'OK' or 'ERROR'"), ({"description": 5}, "description: Input should be a valid string"),
    ({"span_id": "b"}, "span_id: String should match pattern"), ({"start_time": "2026-12-27T04:13:22"}, "start_time: Input should have timezone info"), ({"start_time": "yesterday"}, "start_time: Input should be a valid datetime"),
    ({"call": CALL | {"input_tokens": "12"}}, "call.input_tokens: Input should be a valid integer"), ({"rules": [RULE, RULE | {"passed": "no"}]}, "rules.1.passed: Input should be a valid boolean")])
def test_wrong_kind_raises_validation_error(change, said):
    with pytest.raises(ValidationError) as error:
        read(**change)
    assert wrong(error.value).startswith(said)


def test_rule_validation():
    assert Rule.model_validate_json(Rule(**RULE).model_dump_json()) == Rule(**RULE)
    for change in ({"needed": None}, {"extra": 1}):
        with pytest.raises(ValidationError):
            Rule(**RULE | change)


def test_evidence_round_trip():
    span = read()
    assert [(one.part, one.line, one.facts) for one in span.evidence] == [(1, 2, [3, 5])] and Span.model_validate_json(span.model_dump_json(exclude_defaults=True)) == span
    assert "evidence" not in span.model_copy(update={"evidence": []}).model_dump_json(exclude_defaults=True)
    with pytest.raises(ValidationError) as error:
        read(evidence=[{"part": 1, "line": 2, "facts": [], "extra": 1}])
    assert wrong(error.value) == "evidence.0.extra: Extra inputs are not permitted"
