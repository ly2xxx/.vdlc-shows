"""The fact behind every line, with a replaced model."""
from __future__ import annotations

import json

import pytest
from test_scripts import valid
from vdlc_shows import llm, settings, sourced, trace
from vdlc_shows.record import Evidence, Notes

FACTS = {"sections": [{"title": "Test Wire: A Kettle", "lines": ["The kettle whistled 7 times.", "The neighbours\ncounted  every one."]}, {"title": "Empty"}, {"title": "Table", "lines": ["Kettles | 7"]}]}


@pytest.fixture
def ask(folder, tmp_path, monkeypatch):
    """Runs `evidence` in a saved step with the model's answer; gives the evidence, the prompt and the saved step."""
    monkeypatch.setenv("RUN_NOTES", str(tmp_path / "notes"))
    monkeypatch.setenv("OLLAMA_API_KEY", "a-long-secret-key")

    def use(answer, script=None):
        prompts = []

        def send(prompt, model, timeout):
            prompts.append(prompt)
            if isinstance(answer, Exception):
                raise answer
            return {"message": {"content": json.dumps(answer)}}
        monkeypatch.setattr(llm, "_send", send)
        with trace.stage("write"):
            found = sourced.evidence(settings.load(folder), script or valid(), FACTS)
        spans = Notes.model_validate_json((tmp_path / "notes/2-write.json").read_text(encoding="utf-8")).spans
        return found, prompts, next(one for one in spans if one.name == "Name the facts")
    return use


def test_numbered_numbers_every_line_across_sections():
    assert sourced.numbered(FACTS) == [(1, "Test Wire: A Kettle", "The kettle whistled 7 times."), (2, "Test Wire: A Kettle", "The neighbours counted every one."), (3, "Table", "Kettles | 7")]
    assert sourced.numbered({}) == sourced.numbered({"sections": None}) == sourced.numbered({"sections": [{"title": None, "lines": None}]}) == []


def test_evidence_asks_once_with_name_the_facts(ask):
    found, (prompt,), step = ask({"lines": [{"part": 1, "line": 2, "facts": [2, 1, 2]}, {"part": 2, "line": 1, "facts": []}]})
    assert prompt.startswith("Name the facts\n") and "\n1. [Test Wire: A Kettle] The kettle whistled 7 times.\n" in prompt and "\n3. [Table] Kettles | 7\n" in prompt
    segments = valid()["segments"]
    assert all(f"\npart {i}, line {j}: {line['text']}\n" in prompt for i, segment in enumerate(segments, 1) for j, line in enumerate(segment["lines"], 1))
    assert found == step.evidence == [Evidence(part=1, line=2, facts=[1, 2]), Evidence(part=2, line=1, facts=[])]
    exist, all_have = step.rules
    assert (exist.name, exist.passed, exist.needed, exist.found) == ("named facts exist", True, "facts from 1 to 3, lines of the set", "0 that don't exist")
    assert (all_have.name, all_have.passed, all_have.found, all_have.problems) == ("every line about the news has a fact", False, "1 of 2 lines have one", ["part 2, line 1 has no fact"])
    assert step.attributes == {"language": "en"} and step.status == "OK"


def test_evidence_drops_unknown_lines_and_facts(ask):
    answer = {"lines": [{"part": 1, "line": 1, "facts": [3, 4, 0, True, "1"]}, {"part": 99, "line": 1, "facts": [1]}, {"part": 1, "line": 99, "facts": [1]}, {"part": 1, "line": 0, "facts": [1]}, {"part": "1", "line": 1, "facts": [1]},
                        "part 1", {"part": 1, "line": 2, "facts": None}, {"part": 1, "line": 2, "facts": [77]}, {"part": 1, "line": 1, "facts": [2]}]}
    found, _, step = ask(answer)
    assert found == [Evidence(part=1, line=1, facts=[2, 3]), Evidence(part=1, line=2, facts=[])]   # named twice: both count; only an invented fact: none
    assert not step.rules[0].passed and step.rules[0].found == "11 that don't exist" and "part 1, line 1: there is no fact 4" in step.rules[0].problems and "part 1, line 2: there is no fact 77" in step.rules[0].problems


def test_a_joke_line_is_not_returned(ask):
    """The model leaves it out, and then no rule asks for its fact."""
    found, (prompt,), step = ask({"lines": [{"part": 1, "line": 1, "facts": [1]}]})
    assert "Leave out lines that are only a joke" in prompt and found == [Evidence(part=1, line=1, facts=[1])] and [rule.passed for rule in step.rules] == [True, True]


@pytest.mark.parametrize("answer", [[], {}, {"lines": None}, {"lines": {}}, "no"])
def test_an_answer_of_another_shape_names_nothing(ask, answer):
    found, _, step = ask(answer)
    assert found == step.evidence == [] and step.end_time


def test_a_model_that_does_not_answer_costs_only_the_evidence(ask, capsys):
    found, _, step = ask(ConnectionError("the secret address of the service"))
    assert found == [] and step.status == "ERROR" and "secret" not in step.model_dump_json()
    out = capsys.readouterr().out
    assert "::warning title=The run's notes::no facts are named behind the lines (" in out and "secret" not in out


def test_a_set_that_is_not_one_costs_only_the_evidence(ask, capsys):
    found, _, step = ask({"lines": []}, script={"title": "Not a script"})
    assert found == [] and step.status == "ERROR" and "(KeyError)" in capsys.readouterr().out
