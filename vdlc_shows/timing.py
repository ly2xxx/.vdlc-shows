"""How long a set runs: its words or Chinese characters, a breath after each line, and the room's laughs."""
from __future__ import annotations

import json
import re
from pathlib import Path

CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
WORDS_PER_SECOND = 2.6
CHARS_PER_SECOND = 4.2   # Chinese
BREATH = 0.35   # after every line
GAP = 0.4       # between two segments
LEAD, WALK_OFF, END_CARD = 1.4, 1.6, 3.0   # walking on before the set, walking off after it, and the last screen
EDGES = (LEAD, WALK_OFF, END_CARD)
FPS = 24
OPENING, CLOSING = "“‘（《「『([<", "，。！？、；：”’）》」』…—,.!?;:)]>%"   # what stays with the character after it, and before it
LATIN = "A-Za-zÀ-ÖØ-öø-ɏ"   # with the accented letters of European names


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


def tokens(text: str) -> list[str]:
    """The pieces a caption lights up one by one: words; in Chinese each character with its punctuation, and each run of Latin letters or
    digits, with a space that came before it."""
    if not CJK.search(text):
        return text.split()
    out, pending = [], ""
    for m in re.finditer(rf"[{LATIN}0-9][{LATIN}0-9'’.\-]*|\S", text):
        piece = m.group()
        if piece in OPENING:
            pending += piece
        elif out and piece[0] in CLOSING and not pending:
            out[-1] += piece
        else:
            space = " " if m.start() and text[m.start() - 1] == " " and out else ""
            out.append(space + pending + piece)
            pending = ""
    return out + [pending] if pending else out


def apply_timing(folder: Path, script: dict) -> bool:
    """Give each line of the script its recorded length, file and parts from the folder's timing.json; False when nothing was recorded."""
    path = Path(folder) / "timing.json"
    if not path.exists():
        return False
    saved = json.loads(path.read_text(encoding="utf-8"))["lines"]
    lines = [line for segment in script["segments"] for line in segment["lines"]]
    if len(saved) != len(lines):
        raise ValueError("timing.json does not match script.json: record the voice again")
    for line, voiced in zip(lines, saved):
        line.update({key: voiced[key] for key in ("speech", "voice_file", "parts") if key in voiced})
    return True


def clock(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 60}:{total % 60:02d}"
