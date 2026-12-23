"""How long a set runs: its words or Chinese characters, a breath after each line, and the room's laughs."""
from __future__ import annotations

import re

CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
WORDS_PER_SECOND = 2.6
CHARS_PER_SECOND = 4.2   # Chinese
BREATH = 0.35   # after every line
GAP = 0.4       # between two segments


# The reactions and sounds there are: a beat needs one of these words, or the room stays silent.
BEATS = ("laugh", "applause", "cheer", "groan", "gasp", "shout", "roar", "rimshot", "trombone", "air horn", "error chime", "dial-up")


def beat_seconds(beat: str) -> float:
    """How long the room reacts, or the sound plays, before the next line."""
    if not beat:
        return 0.0
    low = beat.casefold()
    for seconds, words in ((2.2, ("big", "applause", "cheer", "roar")), (1.9, ("trombone", "dial-up")), (1.6, ("laugh", "groan", "shout"))):
        if any(word in low for word in words):
            return seconds
    return 1.2


def speech_seconds(line: dict) -> float:
    """The recorded length once the line has been voiced, else an estimate."""
    if line.get("speech") is not None:
        return float(line["speech"])
    text = line.get("text", "")
    if CJK.search(text):
        return len(CJK.findall(text)) / CHARS_PER_SECOND + len(re.findall(r"[A-Za-z0-9]+", text)) / WORDS_PER_SECOND
    return len(text.split()) / WORDS_PER_SECOND


def line_seconds(line: dict) -> float:
    return speech_seconds(line) + BREATH + beat_seconds(line.get("beat", ""))


def timeline(script: dict) -> list[dict]:
    """Every line in order: its segment's position and name, the line itself, its start and its length."""
    out, start = [], 0.0
    for index, segment in enumerate(script.get("segments", [])):   # by position: two segments may share a name
        start += GAP if index else 0.0
        for line in segment.get("lines", []):
            seconds = line_seconds(line)
            out.append({"index": index, "segment": segment.get("name", ""), "line": line, "start": start, "seconds": seconds})
            start += seconds
    return out


def length(script: dict) -> float:
    """The whole set in seconds, before the walk-on and the end card."""
    rows = timeline(script)
    return rows[-1]["start"] + rows[-1]["seconds"] if rows else 0.0


def clock(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 60}:{total % 60:02d}"
