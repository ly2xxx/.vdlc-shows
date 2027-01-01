"""A Short: the best parts of an English set, in one upright video of at most as many seconds as the show's `short` says.

The model reads the finished set and ranks its best clips; script.json keeps them under "short", the best first. The filming takes from the
top as many as fit, by their recorded lengths, so a clip that runs long costs only itself. A set without a list, such as one from before,
gets the clips of a fixed rule: the loudest laughs with the shortest way to them.
"""
from __future__ import annotations

import json
import time

from . import llm, scripts, timing, trace
from .record import Rule
from .settings import Show

EDGES = (0.35, 0.0, 4.0)   # he talks at once, doesn't walk off, and stays for the question and the calendar's page
RANKED = 5      # clips to ask for: one of the first may be too long for what is left
ENOUGH = 0.8    # of the time there is: below it, clips of the rule fill up what the model left
OPENING = 15.0  # seconds: a first line longer than this is no opening
TRIES, WAIT = 2, 20
LAUGHS = ("laugh", "applause", "cheer", "roar")


def wanted(show: Show, script: dict) -> bool:
    """Only English videos are posted, so only an English set has a Short."""
    return bool(show.short) and script.get("lang", show.languages[0]) == "en"


def _lines(script: dict, clip: dict) -> list[dict]:
    return script["segments"][clip["part"] - 1]["lines"][clip["from"] - 1:clip["to"]]


def _seconds(script: dict, clip: dict) -> float:
    return sum(map(timing.line_seconds, _lines(script, clip)))


def _laughs(line: dict) -> bool:
    return any(word in (line.get("beat") or "").casefold() for word in LAUGHS)


def opening(script: dict) -> dict | None:
    """The first line of part 1, which says the news, when it is short enough to open with."""
    first = {"part": 1, "from": 1, "to": 1}
    return first if script["segments"] and script["segments"][0]["lines"] and _seconds(script, first) <= OPENING else None


def opened(script: dict, clips: list[dict]) -> list[dict]:
    """The clips with the news in front, unless the best one begins with it. Part 1 plays once."""
    first = opening(script)
    return [first, *(clip for clip in clips if clip["part"] != 1)] if first and clips and clips[0]["part"] != 1 else clips


def problem(show: Show, script: dict, clip: object) -> str:
    """What is wrong with one clip, or nothing."""
    if not isinstance(clip, dict) or not all(type(clip.get(key)) is int for key in ("part", "from", "to")):
        return 'each clip needs whole numbers for "part", "from" and "to"'
    parts, name = script["segments"], f"part {clip['part']}, lines {clip['from']} to {clip['to']}"
    if not 1 <= clip["part"] <= len(parts) or not 1 <= clip["from"] <= clip["to"] <= len(parts[clip["part"] - 1]["lines"]):
        return f"{name}: there are no such lines"
    if clip["part"] in scripts.calendars(script):
        return f"{name}: the calendar is on the closing screen"
    if not _laughs(_lines(script, clip)[-1]) and {key: clip[key] for key in ("part", "from", "to")} != opening(script):
        return f"{name}: it doesn't end on a line with a laugh"
    room = show.short - EDGES[0] - EDGES[2]
    return f"{name}: it takes {_seconds(script, clip):.0f} seconds, and {room:.0f} is the most" if _seconds(script, clip) > room else ""


def by_rule(show: Show, script: dict) -> list[dict]:
    """Each part up to its loudest laugh, the loudest and quickest first. The last part says goodbye, so it comes last."""
    out = []
    for number, segment in enumerate(script["segments"], 1):
        ends = [(-timing.beat_seconds(line.get("beat", "")), n) for n, line in enumerate(segment["lines"], 1) if _laughs(line)]
        if ends:
            loud, last = min(ends)
            clip = {"part": number, "from": 1, "to": last}
            out.append((number == len(script["segments"]), loud, _seconds(script, clip), number, clip))
    return [clip for *_, clip in sorted(out, key=lambda one: one[:4]) if not problem(show, script, clip)]


def prompt(show: Show, script: dict) -> str:
    """What the model is asked. It sees the finished set, with the lengths and the laughs."""
    out = [f"Choose the best moments of a stand-up set for a YouTube Short: one upright video of at most {show.short} seconds, for people who have never seen the show.",
           f"The show is {show.name}. The comic is {show.host}, a cartoon character. This headline stays on the screen the whole time: {script['title']}", f"The story: {script['logline']}", "",
           "The set. After each line: its length, and how the room reacts."]
    for number, segment in enumerate(script["segments"], 1):
        if number in scripts.calendars(script):
            continue
        out += ["", f"Part {number} (on the screen: {segment['hook']})"]
        out += [f"  {n}. {line['text']} ({timing.speech_seconds(line):.0f} s{', ' + line['beat'] if line.get('beat') else ''})" for n, line in enumerate(segment["lines"], 1)]
    start = ("The video first plays line 1 of part 1, the news, and then your clips. So everybody has heard that line, and no other. Name part 1 only when its clip is the funniest of all, and then put it first."
             if opening(script) else "The first clip decides whether anyone stays: a stranger must see at once what it is about.")
    return "\n".join([*out, "", f"""Rank the {RANKED} best clips, the funniest first. The video plays them in your order, as many as fit.
- A clip is a part from its first line up to a punchline, which is a line with a laugh. The first lines say what happened, so they always play. Stop at the best laugh.
- Funny means that a stranger would repeat it to a friend: a surprise, a clear picture, or a feeling everybody knows. The marked laughs only say where the punchlines are, so judge the words yourself.
- Nobody has heard the other parts. A later part often comes back to an earlier joke, such as "that kettle again": a stranger doesn't get it, so leave it out. For each clip, say in "needs" what a stranger must have heard in another part, or "nothing".
- {start}
- Of two equally funny clips, the shorter one first. No clip that only says goodbye. One clip from a part at most.
Answer with one JSON object: {{"clips": [{{"part": 4, "to": 2, "needs": "nothing", "why": "in at most 12 words, why it is funny"}}]}}"""])


def choose(show: Show, script: dict) -> tuple[list[dict], str]:
    """(the ranked clips, how they were chosen). Whatever the model does, there is an answer: a Short is no reason to lose an episode."""
    with trace.span("Choose the Short's clips"):
        clips, how, why = _choose(show, script)
        trace.note(how=how, clips=[f"part {clip['part']}, lines {clip['from']} to {clip['to']}" + (f": {why[clip['part']]}" if why.get(clip["part"]) else "") for clip in clips])
    return clips, how


def _choose(show: Show, script: dict) -> tuple[list[dict], str, dict[int, str]]:
    """`choose`, with what the model says of each part it chose."""
    said, why = "the model gave none", {}
    for tries in range(TRIES):
        try:
            answer = llm.chat_json(prompt(show, script), show.text_model)
        except Exception as error:   # the service, not the set
            said = f"the model did not answer ({type(error).__name__})"
            if isinstance(error, llm.LlmError) and not llm.available():
                break
            if tries < TRIES - 1:
                time.sleep(WAIT)
            continue
        listed, clear, unclear, bad = answer.get("clips") if isinstance(answer, dict) else None, {}, {}, ""
        for clip in listed if isinstance(listed, list) else []:
            whole = {"part": clip.get("part"), "from": 1, "to": clip.get("to")} if isinstance(clip, dict) else clip   # with the set-up, whatever it says
            if wrong := problem(show, script, whole):
                bad = bad or wrong
                trace.record_rule(Rule(name="fits the Short", needed=f"lines of one part that end on a laugh, in {show.short - EDGES[0] - EDGES[2]:.0f} seconds at most", found=json.dumps(whole, ensure_ascii=False), passed=False, problems=[wrong]))
            elif whole["part"] not in clear | unclear:
                alone = str(clip.get("needs") or "nothing").strip(" .").casefold() in ("nothing", "none", "no")
                (clear if alone else unclear)[whole["part"]] = whole
                why[whole["part"]] = " ".join(str(clip.get("why") or "").split())
        if clear or unclear:
            return _with_news(script, [*clear.values(), *unclear.values()][:RANKED], "ranked by the model", why)   # one that needs another part only when nothing else is left
        said = bad or said
    return _with_news(script, by_rule(show, script), f"by the fixed rule, because {said}", {})


def _with_news(script: dict, clips: list[dict], how: str, why: dict[int, str]) -> tuple[list[dict], str, dict[int, str]]:
    """What `_choose` gives, with the news in front where it belongs."""
    out = opened(script, clips)
    return out, how, why if out is clips else why | {1: "the news first"}


def _taken(show: Show, script: dict, ranked: list[dict], good: int) -> list[dict]:
    """As many clips as fit, in their order. The first `good` are chosen; the others only fill up."""
    room, taken, parts = show.short - EDGES[0] - EDGES[2], [], set()
    for n, clip in enumerate(ranked):
        long = _seconds(script, clip) + (timing.GAP if taken else 0.0)
        used = sum(_seconds(script, one) for one in taken) + timing.GAP * max(0, len(taken) - 1)
        if clip["part"] in parts or long > room - used or n >= good and used >= ENOUGH * room:
            continue
        taken.append(clip)
        parts.add(clip["part"])
    return taken if any(_laughs(_lines(script, clip)[-1]) for clip in taken) else []


def cut(show: Show, script: dict) -> dict:
    """The set of the Short: the script with only the parts that fit, the news first and then the best. Its lines keep their recorded voice.
    The calendar's card, when the set has one, stands beside them for the closing screen."""
    listed, rule = script.get("short") if isinstance(script.get("short"), list) else [], by_rule(show, script)
    good = [clip for clip in listed if not problem(show, script, clip)]
    taken = _taken(show, script, [*good, *rule] if good else opened(script, rule), len(good)) or _taken(show, script, rule, 0)   # the news alone is no Short
    if not taken:
        raise ValueError(f"no part of the set ends on a laugh within {show.short} seconds, so there is no Short")
    page = {"calendar": script["segments"][number - 1]["card"] for number in scripts.calendars(script)}
    return script | page | {"segments": [script["segments"][clip["part"] - 1] | {"lines": _lines(script, clip)} for clip in taken]}


def length(cut_script: dict) -> float:
    """The whole Short in seconds, with its closing question."""
    return EDGES[0] + timing.length(cut_script) + EDGES[1] + EDGES[2]
