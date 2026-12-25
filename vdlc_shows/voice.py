"""The host's voice: every line of a script as a WAV file, and timing.json with how long each one really takes.

Kokoro speaks (an open-source text-to-speech model, Apache-2.0; about 350 MB, downloaded once and kept for every show).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import urllib.request
from collections.abc import Callable
from pathlib import Path

import numpy as np
import soundfile as sf

from . import aloud, settings, sfx, timing

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SHA256 = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
          "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
Speak = Callable[[str, float], tuple[np.ndarray, int]]


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def models() -> Path:
    """The folder with the model's files. A file with the wrong hash is fetched again, and a wrong download is refused."""
    folder = Path(os.environ.get("VDLC_SHOWS_MODELS") or Path.home() / ".cache/vdlc-shows/kokoro")
    folder.mkdir(parents=True, exist_ok=True)
    for name, wanted in SHA256.items():
        target, part = folder / name, folder / f"{name}.part"
        if target.exists() and _sha256(target) == wanted:
            continue
        target.unlink(missing_ok=True)   # a workflow must never keep a damaged one
        print(f"downloading {name} ...", file=sys.stderr)
        try:
            with urllib.request.urlopen(RELEASE + name, timeout=60) as answer, part.open("wb") as file:
                shutil.copyfileobj(answer, file)
            if _sha256(part) != wanted:
                raise OSError(f"{name} is not the file it should be (wrong SHA-256), so it was deleted")
            part.replace(target)
        finally:
            part.unlink(missing_ok=True)
    return folder


def model():
    """The voice model, ready to speak. Loading it takes a while: load it once for several voices."""
    from kokoro_onnx import Kokoro
    folder = models()
    return Kokoro(*(str(folder / file) for file in SHA256))


def narrator(name: str, words: dict | None = None, loaded=None) -> Speak:
    """The English voice of that name, for any program: a sentence and a pace in, its sound out. `words` is an [aloud] table."""
    loaded = loaded or model()
    if name not in loaded.get_voices():
        raise ValueError(f"the voice model has no voice {name}")
    accent = "en-gb" if name.startswith("b") else "en-us"   # bm_daniel is British, am_puck American
    return lambda text, pace: loaded.create(aloud.speakable(text, words or {}), voice=name, speed=pace, lang=accent)


def speaker(show: settings.Show, language: str) -> Speak:
    """The show's voice for this language: a sentence and a pace in, its sound out."""
    loaded, name = model(), show.voice(language)
    english = narrator(name, show.aloud, loaded)
    if language != "zh":
        return english
    sounds = aloud.mandarin(loaded.tokenizer, show.aloud)
    return lambda text, pace: loaded.create(sounds(text), voice=name, speed=pace, is_phonemes=True)


def trim(samples: np.ndarray, floor: float = 0.01) -> np.ndarray:
    """The samples without the silence at both ends, but for a moment."""
    loud = np.flatnonzero(np.abs(samples) > floor)
    pad = int(0.04 * sfx.RATE)
    return samples[max(0, loud[0] - pad):loud[-1] + pad] if len(loud) else samples


def say(line: dict, speak: Speak) -> tuple[np.ndarray, list[dict]]:
    """(the line's sound, its parts: how many of the caption's pieces are said between which seconds)."""
    written, said = aloud.sentences(line["text"]), aloud.sentences(line.get("say") or line["text"])
    if not written or len(written) != len(said):
        raise ValueError(f"\"say\" needs the same sentences as \"text\": {line['text']}" if written else "a line has no text")
    pieces, parts, length = [], [], 0
    for n, (sentence, words) in enumerate(zip(written, said)):
        samples, rate = speak(words, aloud.speed(line))
        if rate != sfx.RATE:
            raise ValueError(f"the voice came at {rate} Hz, not {sfx.RATE}")
        samples = trim(np.asarray(samples, dtype=np.float32).reshape(-1))
        if n:
            breath = np.zeros(int(aloud.pause(written[n - 1]) * sfx.RATE), np.float32)
            pieces.append(breath)
            length += len(breath)
        pieces.append(samples)
        parts.append({"words": len(timing.tokens(sentence)), "start": round(length / sfx.RATE, 3), "end": round((length + len(samples)) / sfx.RATE, 3)})
        length += len(samples)
    return np.concatenate(pieces), parts


def record(show: settings.Show, folder: Path, speak: Speak | None = None) -> Path:
    """Say every line of the folder's script.json into folder/voice, and write folder/timing.json once they are all there; gives its path."""
    folder = Path(folder)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    language = script.get("lang", show.languages[0])
    if language not in show.languages:
        raise ValueError(f"script.json is in {language}, which is not one of the show's languages")
    out = folder / "timing.json"
    shutil.rmtree(folder / "voice", ignore_errors=True)   # an earlier recording, whole or half made
    out.unlink(missing_ok=True)
    speak = speak or speaker(show, language)
    (folder / "voice").mkdir()
    lines = []
    for number, segment in enumerate(script["segments"], 1):
        for n, line in enumerate(segment["lines"], 1):
            samples, parts = say(line, speak)
            name = f"voice/{number:02}-{n:02}.wav"
            sf.write(folder / name, samples, sfx.RATE)
            lines.append({"speech": round(len(samples) / sfx.RATE, 3), "voice_file": name, "parts": parts})
    out.write_text(json.dumps({"voice": show.voice(language), "lines": lines}, indent=1) + "\n", encoding="utf-8")
    return out
