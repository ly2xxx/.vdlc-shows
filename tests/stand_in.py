"""Runs an engine command as the workflow does, with stand-ins for the model, the voice, ffmpeg and the mail server.

STAND_IN_FAILS names what must fail, such as "film-zh film-short book-en", "slow-film" to run out of time, "news" for a day without any, or "repeat" for a day after an episode with the first story's news; STAND_IN_CALLS is the folder where it notes what was asked.
"""
import json
import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(1, os.environ["PYTHONPATH"])
COMMAND, CALLS, FAILS = sys.argv[1], Path(os.environ["STAND_IN_CALLS"]), os.environ.get("STAND_IN_FAILS", "").split()


def chat(prompt, model):
    from test_write import chinese, english
    with (CALLS / "model.txt").open("a", encoding="utf-8") as file:
        file.write(f"{model}: {prompt.splitlines()[0]}\n")
    if prompt.startswith("Find repeats"):
        return {"same": [{"n": 1, "episode": 1}]}
    if prompt.startswith("Pick stories"):
        if "find" in FAILS:
            raise OSError("no answer")
        news = json.loads(prompt.split("\n", 1)[1])   # the newest first
        return {"stories": [{"items": [one["n"]], "title": one["title"], "why": "why", "angle": "angle", "hook": "hook", "joke": "joke"} for one in reversed(news)]}
    if prompt.startswith("Choose the best moments"):
        return {"clips": [{"part": 3, "to": 4, "needs": "nothing"}, {"part": 1, "to": 4, "needs": "nothing"}, {"part": 9, "to": 1}]}
    if prompt.startswith("Name the facts"):
        return {"lines": [{"part": 1, "line": 1, "facts": [1]}, {"part": 2, "line": 3, "facts": []}, {"part": 2, "line": 1, "facts": [99]}]}
    if "write" in FAILS or any(f"write-{word}" in FAILS and word in prompt for word in ("Lift", "Chair", "zh")):
        return {"title": "Not a script"}
    if "zh" in prompt.splitlines()[0]:
        return chinese()
    script = english(title="The $(touch hacked) `lift`")
    for segment in script["segments"]:
        segment["lines"][-1]["beat"] = "big laugh"
    return script


def speaker(show, language):
    import numpy as np
    from vdlc_shows import sfx
    if f"voice-{language}" in FAILS:
        raise OSError("the voice model could not be downloaded")
    return lambda words, pace: (np.full(int(sfx.RATE * 0.05 * len(words)), 0.2, np.float32), sfx.RATE)


def render(stage, sound, frames, out):
    kind = out.stem.rsplit("-", 1)[-1]
    if f"film-{kind if kind in ('zh', 'short') else 'en'}" in FAILS:
        raise OSError("ffmpeg ended with 1: no space left")
    out.write_bytes(b"video" * 1000)


def send(show, subject, body_file, files):
    if not os.environ["MAIL_PASSWORD"]:
        return False
    (CALLS / "mail.txt").open("a", encoding="utf-8").write(json.dumps([subject, body_file.read_text(encoding="utf-8")[:200], [file.name for file in files]]) + "\n")
    return True


def make(show, folder):
    if f"book-{'zh' if folder.name.endswith('-zh') else 'en'}" in FAILS:
        raise OSError("the font is missing")
    return whole(show, folder)


if f"slow-{COMMAND}" in FAILS:
    sys.exit(143)
if COMMAND in ("find", "write"):   # each loads only what it needs: some of it is slow
    from vdlc_shows import llm
    llm._send = lambda prompt, model, timeout: {"message": {"content": json.dumps(chat(prompt, model))}, "prompt_eval_count": len(prompt) // 4, "eval_count": 200}
    if "news" in FAILS:
        from vdlc_shows import topics
        topics.suggest = lambda show, items, done: []
elif COMMAND == "voice":
    from vdlc_shows import voice
    voice.speaker = speaker
elif COMMAND in ("film", "short"):
    from vdlc_shows import film
    film.render, film.loudness = render, lambda video: "-15.0 LUFS"
elif COMMAND == "book":
    import reportlab
    from vdlc_shows import book
    vera = tuple(str(Path(reportlab.__file__).parent / "fonts" / name) for name in ("Vera.ttf", "VeraBd.ttf"))
    book.FONTS, whole, book.make = {"en": vera, "zh": vera}, book.make, make
elif COMMAND == "mail":
    from vdlc_shows import mail
    mail.send = send
sys.argv[0] = "vdlc_shows"
runpy.run_module("vdlc_shows", run_name="__main__")
