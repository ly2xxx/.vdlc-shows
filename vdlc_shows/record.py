"""What the run's notes must look like.

The book's idea: Pydantic (chapter 2), clear objects that can be checked. A class lists its fields and their kinds; Pydantic refuses a field
that is missing, unknown or of another kind, and says which one, so a mistake shows where it is made and not weeks later in a strange page.
This is the real library, not a copy of the idea: it checks the notes when they are saved and again when somebody reads them.
"""
from __future__ import annotations

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

Value = str | bool | int | float | list[str]   # what OpenTelemetry allows as an attribute, as far as we need it


class Strict(BaseModel):
    """No unknown field, and no guessing: "5" is not a number here."""
    model_config = ConfigDict(extra="forbid", strict=True)


class Event(Strict):
    """Something that happened at one moment of a step."""
    name: str
    timestamp: AwareDatetime   # a time without its zone is refused
    attributes: dict[str, Value]


class Call(Strict):
    """One question to the model: what was asked, what came back and what it used. How long it took is its span's time."""
    model: str
    prompt: str                         # empty when it may not be shown: `private` of its span, or of a step around it, says why
    prompt_letters: int                 # of the whole question, also when `prompt` has less of it
    prompt_sha256: str                  # its fingerprint: the same question always has the same one
    continues: str | None = None        # the span of an earlier question that begins with the same words; `prompt` has only the rest
    answer: dict | list | str | None = None   # as JSON, or the model's words when they are not what was asked for
    input_tokens: int | None = None     # as the service counts them; none when it doesn't say
    output_tokens: int | None = None
    requests: int = 0                   # 2 when the first answer could not be read


class Rule(Strict):
    """One rule that was asked: what it needed, what it found, and what is wrong in the words the model gets."""
    name: str
    needed: Value
    found: Value
    passed: bool
    problems: list[str]


class Evidence(Strict):
    """Where a line of the set comes from: the numbers of the facts that say it, none when no fact does."""
    part: int
    line: int
    facts: list[int]


class Span(Strict):
    """One step. The names are OpenTelemetry's; `private`, `call`, `rules` and `evidence` are ours."""
    name: str
    trace_id: str = Field(pattern="^[0-9a-f]{32}$")
    span_id: str = Field(pattern="^[0-9a-f]{16}$")
    parent_id: str | None = Field(pattern="^[0-9a-f]{16}$")
    start_time: AwareDatetime
    end_time: AwareDatetime | None = None   # none: it is still going on, or it was stopped
    status: Literal["UNSET", "OK", "ERROR"] = "UNSET"   # OK or ERROR once it has ended
    description: str = ""   # what went wrong
    private: str = ""       # why the model's question in this step may not be shown
    attributes: dict[str, Value] = Field(default_factory=dict)
    events: list[Event] = Field(default_factory=list)
    call: Call | None = None
    rules: list[Rule] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class Notes(Strict):
    """The file that one command leaves."""
    trace_id: str = Field(pattern="^[0-9a-f]{32}$")
    run_url: str
    spans: list[Span]


class Run(Strict):
    """An episode's whole trace, from the notes of every machine that worked on it: the file run.json beside its script."""
    version: Literal[1] = 1
    trace_id: str = Field(pattern="^[0-9a-f]{32}$")
    show: str
    episode: str
    run_url: str
    missing: list[str]   # the notes that could not be read
    spans: list[Span]    # the first is the episode itself, then the steps in the order they began


def wrong(error: ValueError) -> str:
    """The first thing that a ValidationError found, in a line: the field, if it got as far as one, and what it should be."""
    first = error.errors()[0]
    return ": ".join(filter(None, (".".join(map(str, first["loc"])), first["msg"])))
