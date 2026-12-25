"""The mix, the mouth and the encoding, with a made-up voice and the invented show's small stage."""
import functools
import json
import os
import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf
from test_voice import SET, Speaker

from vdlc_shows import film, settings, sfx, timing, voice
from vdlc_shows.__main__ import main


APPLAUSE = functools.cache(sfx.applause)   # the slowest sound, the same each time: made once for all these tests


@pytest.fixture(autouse=True)
def _one_applause(monkeypatch):
    monkeypatch.setattr(sfx, "applause", APPLAUSE)


@pytest.fixture
def recorded(folder, tmp_path):
    """An episode with its voice."""
    target = tmp_path / "2026-12-22-kettle"
    target.mkdir()
    (target / "script.json").write_text(json.dumps(SET), encoding="utf-8")
    voice.record(settings.load(folder), target, Speaker())
    return target


@pytest.fixture
def timed(recorded):
    script = json.loads(json.dumps(SET))
    assert timing.apply_timing(recorded, script)
    return script


def level(sound, start, seconds=0.2):
    part = sound[round(start * sfx.RATE):round((start + seconds) * sfx.RATE)]
    return float(np.sqrt(np.mean(part ** 2)))


def test_the_mix_is_as_long_as_the_show_and_follows_the_voice(recorded, timed):
    sound, is_open = film.mix(recorded, timed)
    seconds = timing.LEAD + timing.length(timed) + timing.WALK_OFF + timing.END_CARD
    assert len(is_open) == round(seconds * timing.FPS) and len(sound) == len(is_open) * 1000 and sound.dtype == np.float32
    rows = timing.timeline(timed)
    for row in rows:
        start = timing.LEAD + row["start"]
        assert any(is_open[round((start + 0.1) * timing.FPS):round((start + 0.4) * timing.FPS)])
    quiet = timing.LEAD + rows[1]["start"] - 0.2   # the breath between two lines
    assert not any(is_open[:round(timing.LEAD * timing.FPS) - 1]) and not is_open[round(quiet * timing.FPS)]
    assert level(sound, quiet, 0.15) < 0.05 < level(sound, timing.LEAD + 0.1)


def test_the_room_answers_a_beat_and_claps_at_both_ends(recorded, timed):
    sound, _ = film.mix(recorded, timed)
    last = timing.timeline(timed)[-1]
    laugh = timing.LEAD + last["start"] + last["line"]["speech"] + 0.3
    timed["segments"][-1]["lines"][-1]["beat"] = "not a cue"   # as long as a short one, and silent
    silent, _ = film.mix(recorded, timed)
    before = round((laugh - 0.25) * sfx.RATE)
    assert np.array_equal(sound[:before], silent[:before])   # nobody laughs before the line is over
    assert level(sound, laugh) > 5 * level(silent, laugh)
    assert level(sound, 0.4) > 0.05 and level(sound, len(sound) / sfx.RATE - 4.0) > 0.05


def test_a_loud_sound_is_rounded_off_and_never_clips():
    sound = film.loud(np.array([0.0, 0.1, -0.2, 0.6, -5.0]))
    assert sound[:3] == pytest.approx([0.0, 0.2, -0.4]) and 0.5 < sound[3] < 0.7 and -0.7 <= sound[4] < -0.69


def test_the_mouth_is_shut_in_silence_and_moves_in_a_long_word():
    assert film.mouth(np.zeros(5000, np.float32), 5) == [False] * 5
    long = film.mouth(np.full(24000, 0.3, np.float32), 24)
    assert long[:3] == [True] * 3 and set(long[3:]) == {True, False} and not any(not a and not b for a, b in zip(long, long[1:]))


def test_the_mouth_ignores_a_breath():
    voice = np.concatenate([np.full(3000, 0.3, np.float32), np.full(3000, 0.02, np.float32)])
    assert film.mouth(voice, 6) == [True] * 3 + [False] * 3


def test_openness_follows_the_loudness():
    assert film.openness(np.zeros(5000, np.float32), 5) == [0.0] * 5 and film.openness(np.zeros(0, np.float32), 2) == [0.0] * 2
    steps = np.concatenate([np.full(1000, size, np.float32) for size in (0.3, 0.3, 0.15, 0.03, 0.0, 0.3)])
    assert film.openness(steps, 7) == pytest.approx([1.0, 1.0, 0.5, 0.0, 0.0, 1.0, 0.0], abs=0.01)   # the seventh frame is after the sound


def test_a_recording_at_another_rate_is_refused(recorded, timed):
    sf.write(recorded / "voice/01-02.wav", np.zeros(100, np.float32), 22050)
    with pytest.raises(ValueError, match="01-02.wav is at 22050"):
        film.mix(recorded, timed)


@pytest.fixture
def ffmpeg(tmp_path, monkeypatch):
    """A stand-in for ffmpeg, which a runner may not have: it keeps the frames it was given as the video, or fails."""
    place = tmp_path / "bin/ffmpeg"
    place.parent.mkdir()

    def fake(body='for out; do :; done; echo "$@" >> "$(dirname "$0")/asked"; [ "$out" = - ] || exec cat > "$out"'):
        place.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        place.chmod(0o755)
        monkeypatch.setenv("PATH", f"{place.parent}{os.pathsep}{os.environ['PATH']}")
        return place.parent / "asked"
    return fake


def test_film_gives_the_stage_its_mouth_and_ffmpeg_every_frame(folder, recorded, ffmpeg, capsys):
    asked = ffmpeg()
    assert main(["film", "--show", str(folder), "--episode", str(recorded)]) == 0
    out = recorded / "test-night-2026-12-22-kettle.mp4"
    assert capsys.readouterr().out == f"**{out.name}**: 0:14, {out.stat().st_size / 1e6:.1f} MB\n" and not list(recorded.glob("*.part.mp4"))   # this ffmpeg can't say how loud it is
    script = json.loads(json.dumps(SET))
    timing.apply_timing(recorded, script)
    _, is_open = film.mix(recorded, script)
    size = 64 * 36 * 3
    frames = out.read_bytes()
    assert len(frames) == size * len(is_open) and [frames[n * size] == 250 for n in range(len(is_open))] == is_open
    assert "-s 64x36 -r 24" in asked.read_text() and "-c:v libx264" in asked.read_text() and "-c:a aac" in asked.read_text()


def test_a_failing_ffmpeg_leaves_the_last_video_and_no_half_one(folder, recorded, ffmpeg, capsys):
    out = recorded / "test-night-2026-12-22-kettle.mp4"
    out.write_bytes(b"the last one")
    ffmpeg('echo "no such codec" >&2; for out; do :; done; echo half > "$out"; exit 3')
    assert main(["film", "--show", str(folder), "--episode", str(recorded)]) == 2
    assert "ffmpeg ended with 3: no such codec" in capsys.readouterr().err and out.read_bytes() == b"the last one" and not list(recorded.glob("*.part.mp4"))


@pytest.mark.parametrize("change, said", [("self.duration = 5", "timing must come from vdlc_shows.timing"),
                                          ("self.frame = lambda t: Image.new('RGB', (64, 36 if t < 1 else 38))", "frame 24 of the stage"), ("self.frame = lambda t: Image.new('L', (64, 36))", "frame 0 of the stage")])
def test_a_stage_that_does_not_fit_is_named(folder, recorded, ffmpeg, capsys, change, said):
    ffmpeg()
    path = folder / "stage.py"
    stage = path.read_text(encoding="utf-8")
    assert "+ timing.END_CARD\n" in stage
    path.write_text(stage.replace("+ timing.END_CARD\n", f"+ timing.END_CARD\n        {change}\n"), encoding="utf-8")
    assert main(["film", "--show", str(folder), "--episode", str(recorded)]) == 2 and said in capsys.readouterr().err
    assert not list(recorded.glob("*.mp4"))


def test_film_needs_a_recording(folder, recorded, capsys):
    (recorded / "timing.json").unlink()
    assert main(["film", "--show", str(folder), "--episode", str(recorded)]) == 2 and "record the voice first" in capsys.readouterr().err


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg is not here")
def test_a_real_ffmpeg_makes_a_video_with_sound(folder, recorded):
    out = film.make(settings.load(folder), recorded)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,duration", "-of", "json", str(out)], capture_output=True, text=True, check=True)
    picture, sound = json.loads(probe.stdout)["streams"]
    script = json.loads(json.dumps(SET))
    timing.apply_timing(recorded, script)
    seconds = timing.LEAD + timing.length(script) + timing.WALK_OFF + timing.END_CARD
    assert (picture["codec_name"], picture["width"], picture["height"], sound["codec_name"]) == ("h264", 64, 36, "aac")
    assert float(picture["duration"]) == pytest.approx(seconds, abs=0.1) and float(sound["duration"]) == pytest.approx(seconds, abs=0.1)


def test_the_loudness_is_the_whole_videos(ffmpeg, tmp_path):
    said = "  t: 1.0  I: -30.1 LUFS\\n[Parsed_ebur128_0 @ 0x5] Summary:\\n  Integrated loudness:\\n    I:         -15.2 LUFS\\n    Threshold: -25.6 LUFS\\n"
    asked = ffmpeg(f'echo "$@" > "$(dirname "$0")/asked"; printf "{said}" >&2')
    assert film.loudness(tmp_path / "a video.mp4") == "-15.2 LUFS" and f"-i {tmp_path / 'a video.mp4'} -vn -af ebur128 -f null -" in asked.read_text()
    ffmpeg("exit 1")
    assert film.loudness(tmp_path / "a video.mp4") == ""
