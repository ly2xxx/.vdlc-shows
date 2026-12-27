"""A run's trace as a page that anyone can read on a phone, and as a few lines for a comment.

The book's idea: OpenTelemetry (chapter 8), the half that shows a trace. The real tools (Jaeger and others) draw the spans as bars on a time line
and let you open each one. A pull request can't do that, so this writes them as Markdown: the steps first, long things folded away.
Left out: searching, comparing runs, and drawing.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import scripts, sourced, timing
from .episode import said
from .record import Evidence, Notes, Run, Span
from .settings import LANGUAGES

MOST = 12000   # letters of a short version: a comment holds 65,536, and it shares them with others
START = 160    # letters of a fact, enough to know it


def took(span: Span) -> str:
    return timing.clock((span.end_time - span.start_time).total_seconds()) if span.end_time else "stopped before its end"


def _inside(spans: list[Span], parent: Span) -> list[Span]:
    return [one for one in spans if one.parent_id == parent.span_id]


def _named(spans: list[Span], name: str) -> list[Span]:
    return [one for one in spans if one.name == name]


def _label(span: Span) -> str:
    """Its name, with the title and the language or the episode when it has them."""
    notes = span.attributes
    more = [str(notes["title"])] if notes.get("title") else []
    more += [LANGUAGES[notes["language"]]] if notes.get("language") in LANGUAGES else []
    more += ["Chinese"] if str(notes.get("episode", "")).endswith("-zh") else []
    return said(span.name + (f": {', '.join(more)}" if more else ""))


def _wrong(span: Span, most: int = 1000) -> str:
    return f" – went wrong: {said(span.description[:most])}{'…' if len(span.description) > most else ''}" if span.status == "ERROR" else ""


def _folded(title: str, lines: list[str]) -> list[str]:
    return [f"<details><summary>{title}</summary>", "", *lines, "", "</details>", ""]


def _fenced(text: str) -> list[str]:
    """Text exactly as it is. The fence is longer than any row of backticks in it, so nothing can close it."""
    fence = "`" * max(3, 1 + max(map(len, re.findall("`+", text)), default=0))
    return [f"{fence}text", text, fence]


def _steps(run: Run) -> list[str]:
    whole = run.spans[0]
    out = ["## The steps", "", f"From the first step to the last it took {took(whole)}, waiting for machines included.", ""]
    for stage in _inside(run.spans, whole):
        out.append(f"- **{_label(stage)}**, {took(stage)}{_wrong(stage)}")
        out += [f"  - {_label(one)}, {took(one)}{_wrong(one)}" for one in _inside(run.spans, stage)]
    return [*out, ""]


def _why(run: Run) -> list[str]:
    """The list of the day, the pick, and what was passed over."""
    out, spans = [], run.spans
    for find in _named(spans, "Find the stories"):
        stories = find.attributes.get("stories") or []
        out += [f"The sites had {find.attributes.get('items')} news items. The list of the day, the first one is made:", "", *(f"{n}. {said(story)}" for n, story in enumerate(stories, 1)), ""]
    for pick in _named(spans, "Read the pick"):
        note = f" with the note “{said(pick.attributes['note'])}”" if pick.attributes.get("note") else ""
        out += [f"Picked by {said(pick.attributes.get('asked_by'))}: story {pick.attributes.get('number')}, **{said(pick.attributes.get('story'))}**{note}.", ""]
    over = [f"- {said(rule.found)}. {said('; '.join(rule.problems)).capitalize()}: the rule *{said(rule.name)}* needs {said(rule.needed)}." for one in spans if one.name in ("Choose the stories", "Find repeats") for rule in one.rules if not rule.passed]
    over += [f"- {_label(one)}: {said(one.description)}." for one in spans if re.fullmatch(r"Story \d+", one.name) and one.status == "ERROR"]
    return ["## Why this story", "", *out, *(["Passed over:", "", *over, ""] if over else [])] if out or over else []


def _set(answer: object) -> list[str]:
    """What the model answered: the texts of a set, or whatever it was."""
    texts = scripts.texts(answer) if isinstance(answer, dict) else []
    return [f"- *{said(where)}*: {said(text)}" for where, text in texts] or _fenced(answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False, indent=1))


def _try(run: Run, one: Span) -> list[str]:
    refused = [rule for rule in one.rules if not rule.passed]
    out = [f"**{_label(one)}**, {took(one)}: " + (f"refused, {said(one.description)}." if one.status == "ERROR" else f"passed all {len(one.rules)} rules."), ""]
    for rule in refused:
        out += [f"- *{said(rule.name)}* needed {said(rule.needed)}, found {said(rule.found)}", *(f"  - {said(problem)}" for problem in rule.problems)]
    out += [""] if refused else []
    for call in _inside(run.spans, one) if one.status == "ERROR" else []:
        out += _folded("The refused set", _set(call.call.answer)) if call.call and call.call.answer else []
    return out


def _tries(run: Run) -> list[str]:
    out = []
    for story in run.spans:
        tries = [one for one in _inside(run.spans, story) if re.fullmatch(r"Try \d+", one.name)]
        out += [f"### {_label(story)}", "", *(line for one in tries for line in _try(run, one))] if tries else []
    return ["## The tries of the script", "", "Each set must pass every rule. A refused one goes back to the model with its problems.", "", *out] if out else []


def _lines(run: Run, folder: Path, language: str) -> list[str]:
    """Where the lines of one language's set come from, those without a fact first."""
    asked = [one for one in _named(run.spans, "Name the facts") if one.attributes.get("language") == language]
    evidence = [each for one in asked for each in one.evidence]
    if not evidence:
        return [f"### {LANGUAGES[language]}", "", f"The model named no line{''.join(map(_wrong, asked))}.", ""] if asked else []
    script, facts = (json.loads((folder / f"{name}.json").read_text(encoding="utf-8")) for name in ("script", "facts"))
    known = {number: f"{title}: “{text[:START]}{'…' if len(text) > START else ''}”" for number, title, text in sourced.numbered(facts)}

    def quote(one: Evidence) -> str:
        return f"- “{said(script['segments'][one.part - 1]['lines'][one.line - 1]['text'])}” (part {one.part}, line {one.line})"
    bare, out = [one for one in evidence if not one.facts], [f"### {LANGUAGES[language]}", ""]
    out += ["**No fact was found for these lines. Read them first:**", "", *map(quote, bare), ""] if bare else ["Every line about the news has a fact.", ""]
    rest = [text for one in evidence if one.facts for text in (quote(one), *(f"  - fact {number}, {said(known[number])}" for number in one.facts if number in known))]
    return out + (_folded(f"The lines that have a fact: {len(evidence) - len(bare)}", rest) if rest else [])


def _sources(run: Run, books: list[dict]) -> list[str]:
    out = [text for book in books for text in _lines(run, Path(book["folder"]), book["language"])]
    return ["## Where each line comes from", "", "The model named the facts behind each line about the news, and code checked that they exist. It shows where a line comes from, not that it tells it fairly.", "", *out] if out else []


def _clips(run: Run) -> list[str]:
    out = []
    for one in _named(run.spans, "Choose the Short's clips"):
        out += [f"The clips, best first, {said(one.attributes.get('how'))}:", "", *(f"- {said(clip)}" for clip in one.attributes.get("clips") or ["none"])]
        out += [f"- refused: {said('; '.join(rule.problems))}" for rule in one.rules if not rule.passed] + [""]
    return ["## The Short", "", *out] if out else []


def _path(run: Run, span: Span) -> str:
    """The steps around a question: "Story 2, Try 1"."""
    ids, names = {one.span_id: one for one in run.spans}, []
    while (span := ids.get(span.parent_id)) and span.parent_id != run.spans[0].span_id and span.parent_id:
        names.insert(0, span.name + (f" ({LANGUAGES[span.attributes['language']]})" if span.attributes.get("language") in LANGUAGES else ""))
    return ", ".join(names) or "a question"


def _asked(run: Run) -> list[str]:
    out, ids = [], {one.span_id: one for one in run.spans}
    for one in run.spans:
        if not (call := one.call):
            continue
        tokens = "" if call.input_tokens is None else f", {call.input_tokens:,} tokens read and {call.output_tokens or 0:,} written"
        about = f"{said(_path(run, one))}: {took(one)}{tokens}{_wrong(one)}"
        if not call.prompt:
            out += [f"- {about}. Its {call.prompt_letters:,} letters are not shown.", ""]
        else:
            first = [f"It begins with the whole question of “{said(_path(run, ids[call.continues]))}”, then:", ""] if call.continues in ids else []
            out += _folded(about, [f"To `{call.model}`, {call.prompt_letters:,} letters.", "", *first, *_fenced(call.prompt)])
    return ["## What the model was asked", "", *out] if out else []


def _left_out(run: Run) -> list[str]:
    reasons = list(dict.fromkeys(one.private for one in run.spans if one.private))
    out = [f"- Questions to the model, when {said(reason)}. `run.json` has their length and fingerprint." for reason in reasons]
    out += [f"- The notes in `{name}`: they could not be read." for name in run.missing]
    return ["## What is left out", "", *out, "- Keys, passwords and mail addresses: `***` stands where one was.", "- What happens after the pull request, such as posting the video.", ""]


def page(run: Run, books: list[dict]) -> str:
    """how-it-was-made.md. `books` are the languages that were made, each with its folder."""
    first = json.loads((Path(books[0]["folder"]) / "script.json").read_text(encoding="utf-8"))
    out = ["# How this episode was made", "", f"**{said(first['title'])}**, {said(run.show)}, {run.spans[0].start_time:%-d %B %Y, %H:%M} UTC" + (f", [the run]({run.run_url})" if run.run_url else "") + ".", "",
           "Written by code from the notes that each step left. `run.json` beside this page has the same for a program, and the model's whole answers.", ""]
    for part in (_steps(run), _why(run), _tries(run), _sources(run, books), _clips(run), _asked(run), _left_out(run)):
        out += part
    return "\n".join(out).rstrip() + "\n"


def short_version(notes: Notes) -> str:
    """The steps of one command with their times, and the rules that said no. Never a question or an answer, so it can stand in a comment."""
    out, deep = [], {}
    for one in notes.spans:
        depth = deep[one.span_id] = deep.get(one.parent_id, -1) + 1
        if one.call and one.status != "ERROR":
            continue   # an answered question is part of the step around it
        out.append(f"{'  ' * depth}- {'**' if not depth else ''}{_label(one)}{'**' if not depth else ''}, {took(one)}{_wrong(one, START)}")
        out += [f"{'  ' * depth}  - *{said(rule.name)}* needed {said(rule.needed)}, found {said(rule.found)}" for rule in one.rules if not rule.passed]
    text = "\n".join(out)
    if len(text) > MOST:
        text = text[:MOST - 20].rsplit("\n", 1)[0] + "\n- … and more"
    return text + "\n"
