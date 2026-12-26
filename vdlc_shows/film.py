"""The episode as a video: the frames of the show's own stage, with the recorded voice and the room, through ffmpeg."""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from . import settings, sfx, short, timing


def mouth(voice: np.ndarray, frames: int) -> list[bool]:
    """Open where the voice is loud, one answer a frame. A long loud stretch still shuts it for a moment now and then."""
    hop = sfx.RATE // timing.FPS
    level = np.sqrt(np.mean(voice[:frames * hop].reshape(frames, hop) ** 2, axis=1))
    heard = level[level > 0.001]
    if not len(heard):
        return [False] * frames
    is_open = level > 0.25 * np.percentile(heard, 75)
    held = np.convolve(is_open, [1, 1, 1])[:frames] == 3   # this frame and the two before it
    return [bool(x) for x in is_open & ~(held & (np.arange(frames) % 5 == 0))]


def openness(voice: np.ndarray, frames: int) -> list[float]:
    """How far the mouth is open, 0 to 1 a frame: for a mouth with more than two shapes."""
    hop = sfx.RATE // timing.FPS
    sound = np.zeros(frames * hop, np.float32)
    said = voice[:frames * hop]
    sound[:len(said)] = said
    level = np.sqrt(np.mean(sound.reshape(frames, hop) ** 2, axis=1))
    heard = level[level > 0.001]
    if not len(heard):
        return [0.0] * frames
    size = np.minimum(1.0, level / np.percentile(heard, 85))
    return [round(float(x), 2) if x > 0.18 else 0.0 for x in size]   # a breath is no word


def loud(sound: np.ndarray, gain: float = 2.0, knee: float = 0.5, top: float = 0.7) -> np.ndarray:
    """As loud as other videos (about -15 LUFS). What rises over the knee is rounded off, so nothing clips."""
    size = np.abs(sound) * gain
    over = knee + (top - knee) * np.tanh((size - knee) / (top - knee))
    return (np.sign(sound) * np.where(size > knee, over, size)).astype(np.float32)


def mix(folder: Path, script: dict, edges: tuple[float, float, float] = timing.EDGES) -> tuple[np.ndarray, list[bool]]:
    """(the whole sound, one bool a frame for the mouth): the voice on each line, the room on each beat, applause on and off.
    `edges` are the seconds of walking on, walking off and the last screen."""
    lead, walk_off, last = edges
    end = lead + timing.length(script)
    seconds = end + walk_off + last
    frames = round(seconds * timing.FPS)
    samples = frames * sfx.RATE // timing.FPS
    voice, room = np.zeros(samples + sfx.RATE, np.float32), np.zeros(samples + sfx.RATE, np.float32)

    def put(track: np.ndarray, at: float, sound: np.ndarray) -> None:
        first = round(at * sfx.RATE)
        sound = sound[:max(0, len(track) - first)]
        track[first:first + len(sound)] += sound

    welcome = sfx.applause(lead + 1.2, 240, 11)
    put(room, 0.0, welcome if walk_off else welcome * np.linspace(0.45, 0, len(welcome)))   # softly when he doesn't walk: he is talking already
    for row in timing.timeline(script):
        line, start = row["line"], lead + row["start"]
        said, rate = sf.read(Path(folder) / line["voice_file"], dtype="float32")
        if rate != sfx.RATE:
            raise ValueError(f"{line['voice_file']} is at {rate} Hz, not {sfx.RATE}")
        put(voice, start, said)
        beat = line.get("beat", "")
        sound = sfx.cue(beat, timing.beat_seconds(beat))
        if sound is not None:
            put(room, start + line["speech"] + 0.08, sound)
    goodbye = sfx.cheer(walk_off + last, 12)
    put(room, end - 0.3, goodbye * np.linspace(1, 0, len(goodbye)) ** 0.5)
    return loud(voice[:samples] * 0.9 + room[:samples] * 1.05 + sfx.room_tone(samples)), mouth(voice, frames)


def render(stage, sound: np.ndarray, frames: int, out: Path) -> None:
    """The stage's frames and the sound as an MP4. It has its name only once it is whole."""
    first, half = stage.frame(0.0), out.with_name(f"{out.stem}.part.mp4")
    with tempfile.TemporaryDirectory() as temporary:
        track = Path(temporary) / "sound.wav"
        sf.write(track, sound, sfx.RATE)
        command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{first.width}x{first.height}", "-r", str(timing.FPS), "-i", "-",
                   "-i", str(track), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(half)]
        try:
            with (Path(temporary) / "errors.txt").open("w+", encoding="utf-8", errors="replace") as errors:   # a pipe could fill up and stop it
                ffmpeg = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors)
                try:
                    with ffmpeg.stdin as pipe:
                        for n in range(frames):
                            image = stage.frame(n / timing.FPS) if n else first
                            if (image.size, image.mode) != (first.size, "RGB"):
                                raise ValueError(f"frame {n} of the stage is {image.mode} {image.size}: every one must be RGB and the size of the first")
                            pipe.write(image.tobytes())
                except BrokenPipeError:   # it gave up early, and says why
                    pass
                except BaseException:
                    ffmpeg.kill()
                    ffmpeg.wait()
                    raise
                if ffmpeg.wait():
                    errors.seek(0)
                    raise OSError(f"ffmpeg ended with {ffmpeg.returncode}: {errors.read().strip()[-500:]}")
            half.replace(out)
        finally:
            half.unlink(missing_ok=True)


def loudness(video: Path) -> str:
    """How loud the whole video is, such as "-15.2 LUFS", or nothing when ffmpeg can't tell."""
    said = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    found = re.findall(r"^\s+I:\s+(-?[\d.]+ LUFS)", said, re.M)
    return found[-1] if found else ""


def _recorded(folder: Path) -> dict:
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    if not timing.apply_timing(folder, script):
        raise ValueError(f"{folder.name} has no timing.json: record the voice first")
    return script


def _film(stage, name: str, folder: Path, script: dict, edges: tuple[float, float, float], out: Path) -> Path:
    sound, is_open = mix(folder, script, edges)
    if abs(stage.duration - len(is_open) / timing.FPS) > 0.1:
        raise ValueError(f"the stage's {name} lasts {stage.duration:.1f} seconds and the sound {len(is_open) / timing.FPS:.1f}: its timing must come from vdlc_shows.timing")
    stage.mouth = is_open
    render(stage, sound, len(is_open), out)
    return out


def make(show: settings.Show, folder: Path) -> Path:
    """Film the folder's script.json with its recorded voice, as <prefix>-<episode>.mp4 beside it."""
    folder = Path(folder).resolve()
    script = _recorded(folder)
    return _film(show.module("stage").Show(script), "Show", folder, script, timing.EDGES, folder / f"{show.prefix}-{folder.name}.mp4")


def make_short(show: settings.Show, folder: Path) -> tuple[Path, dict]:
    """Film the best parts of the set, upright, as <prefix>-<episode>-short.mp4 beside it. Gives also what is in it."""
    folder = Path(folder).resolve()
    script = _recorded(folder)
    if not short.wanted(show, script):
        raise ValueError(f"no Short: {'only an English set has one' if show.short else 'show.toml has no short'}")
    best = short.cut(show, script)
    return _film(show.module("stage").Short(best), "Short", folder, best, short.EDGES, folder / f"{show.prefix}-{folder.name}-short.mp4"), best
