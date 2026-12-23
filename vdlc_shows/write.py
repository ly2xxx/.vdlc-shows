"""The scripts of a picked story: the model writes one in each language from the story's facts, and nothing goes on until the checks pass."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

from . import llm, scripts, timing, topics
from .report import warning
from .settings import LANGUAGES, Show

TRIES = 3
WAIT = 20   # seconds before asking again when the model's service fails, longer each time
RULE = "Every number, name and claim in the script comes from the sections below."


def _save(path: Path, content: object) -> None:
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _picked(pick: Path) -> dict:
    try:
        picked = json.loads(pick.read_text(encoding="utf-8"))
    except OSError as error:
        raise ValueError(f"can't read {pick}: {error.strerror}") from error
    fits = isinstance(picked, dict) and isinstance(picked.get("episode"), str) and re.fullmatch(r"\w[\w-]*", picked["episode"]) and isinstance(picked.get("topic"), dict) \
        and re.fullmatch(topics.DAY, str(picked.get("day"))) and isinstance(picked.get("languages"), list)
    if not fits:
        raise ValueError(f"{pick} is not a picked story")
    return picked


def collect(show: Show, topic: dict, note: str) -> dict:
    """The fact sheet: what the show's sources say, with the pitch beside it. The model wrote the pitch: it proves nothing."""
    story = {key: topic.get(key) or "" for key in ("title", *topics.PITCH)} | ({"note": note} if note else {})
    return {"fetched": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "rule": RULE, "story": story} | show.module("sources").facts(topic)


def words(facts: dict) -> int:
    """How much the news says about the story."""
    return sum(len(line.split()) for section in facts["sections"] for line in section["lines"])


def again(prompt: str, problems: list[str], last: dict) -> str:
    """The request after a refused try."""
    return "\n\n".join([prompt, "Previous problems: fix every one and answer again\n" + "\n".join(f"- {problem}" for problem in problems),
                        "Your previous answer\n" + json.dumps(last, ensure_ascii=False)])


def ask(show: Show, facts: dict, language: str, source: dict | None = None, adapted_from: str = "") -> tuple[dict | None, dict]:
    """(a script that passed the checks or None, its report): up to three tries, each told what was wrong with the last."""
    cards, prompt = show.module("checks").CARDS, show.module("prompts").script(facts, language, source)
    problems, script = [], {}
    for tries in range(1, TRIES + 1):
        try:
            answer = llm.chat_json(again(prompt, problems, script) if script else prompt, show.text_model)
        except Exception as error:   # the service, not the set: ask the same again
            print(f"try {tries}: the model did not answer ({type(error).__name__}: {error})", file=sys.stderr)
            if isinstance(error, llm.LlmError) and not llm.available():   # no key: asking again won't help
                return None, {"problems": [str(error)], "tries": tries}
            problems = problems or ["the model did not answer"]
            if tries < TRIES:
                time.sleep(WAIT * tries)
            continue
        script = {"lang": language} | ({"adapted_from": adapted_from} if source else {}) | scripts.tidy(answer, cards)
        problems, names = scripts.check(show, script, facts, language)
        print(f"try {tries}: {len(problems)} problem(s)" + "".join(f"\n- {problem}" for problem in problems))
        if not problems:
            return script, {"problems": [], "names": names, "seconds": round(timing.length(script), 1), "tries": tries}
    return None, {"problems": problems, "tries": TRIES}


def free_name(root: Path, name: str) -> str:
    """The episode's folder name, with -2, -3... when it is taken in any language: an earlier episode is never written over."""
    names = [name, *(f"{name}-{n}" for n in range(2, 1000))]
    return next(free for free in names if not any((root / (free + end)).exists() for end in ("", *(f"-{code}" for code in LANGUAGES))))


def _marker(show: Show, topic: dict, facts: dict, day: str) -> str:
    """The comment that says this story is made. Empty when the show can't mark it."""
    says = show.module("sources").mark(topic, facts, day)
    return f"<!-- {show.prefix}-story {says} -->" if says and not re.search(r"[<>\r\n]", says) else ""


def run(show: Show, pick: Path, root: Path, made: Path) -> int:
    """Write the picked story's episode in each of its languages. `made` says what there is; without a passing script the answer is 1."""
    picked = _picked(pick)
    languages = [code for code in show.languages if code in picked["languages"]] or list(show.languages)
    facts = collect(show, picked["topic"], str(picked.get("note") or ""))
    name, books, failed, source = free_name(root, picked["episode"]), [], [], None
    if words(facts) < show.min_words:
        problem = f"not enough facts: {words(facts)} words, {show.min_words} needed"
        print(f"error: {problem}", file=sys.stderr)
        failed, languages = [{"language": language, "problems": [problem]} for language in languages], []
    for language in languages:
        print(f"== {LANGUAGES[language]}")
        script, report = ask(show, facts, language, source, name)
        if script is None:
            failed.append({"language": language, "problems": report["problems"]})
            print(f"error: no {LANGUAGES[language]} script passed the checks after {report['tries']} tries", file=sys.stderr)
            continue
        source = source or script
        folder = root / (name if language == show.languages[0] else f"{name}-{language}")
        folder.mkdir(parents=True)
        for file, content in (("facts", facts), ("script", script), ("check", report)):
            _save(folder / f"{file}.json", content)
        books.append({"language": language, "folder": folder.as_posix()})
        print(f"{folder}: {script['title']!r}, about {timing.clock(report['seconds'])}; names to read: {', '.join(report['names']) or 'none'}")

    marker = _marker(show, picked["topic"], facts, picked["day"])
    if books and not marker:
        warning(show.name, "this story can't be marked as made, so it could be suggested again")
    made.parent.mkdir(parents=True, exist_ok=True)
    _save(made, {"episode": name, "day": picked["day"], "number": picked.get("number"), "marker": marker, "books": books, "failed": failed})
    return 0 if books else 1
