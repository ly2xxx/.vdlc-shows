"""How long a set runs."""
from __future__ import annotations

import json

import pytest
from vdlc_shows import timing


def test_beat_seconds_and_beats():
    expected = {"": 0.0, "big laugh": 2.2, "applause": 2.2, "Crowd cheers": 2.2, "a roar": 2.2, "sad trombone": 1.9, "dial-up": 1.9,
                "audience laughs": 1.6, "groan": 1.6, "shouts": 1.6, "rimshot": 1.2, "crowd gasps": 1.2, "air horn": 1.2, "error chime": 1.2}
    assert {beat: timing.beat_seconds(beat) for beat in expected} == expected
    assert timing.BEATS == ("laugh", "applause", "cheer", "groan", "gasp", "shout", "roar", "rimshot", "trombone", "air horn", "error chime", "dial-up")


def test_speech_and_line_seconds():
    assert timing.speech_seconds({"text": "word " * 26}) == pytest.approx(10.0)
    assert timing.speech_seconds({"text": "字" * 42 + "。"}) == pytest.approx(10.0)
    assert timing.speech_seconds({"text": "字" * 42 + "VAR 2026"}) == pytest.approx(10.0 + 2 / 2.6)
    assert timing.speech_seconds({"text": "word " * 26, "speech": 4.5}) == 4.5
    assert timing.speech_seconds({"text": ""}) == 0.0
    assert timing.line_seconds({"text": "word " * 26, "beat": "audience laughs"}) == pytest.approx(11.95)


def test_length_timeline_and_clock():
    lines = [{"text": "word " * 26}, {"text": "word " * 13, "beat": "rimshot"}, {"text": "bye"}]
    script = {"segments": [{"name": "Same", "lines": lines[:2]}, {"name": "Same", "lines": lines[2:]}]}
    rows = timing.timeline(script)
    assert [(row["index"], row["segment"], row["line"]) for row in rows] == [(0, "Same", lines[0]), (0, "Same", lines[1]), (1, "Same", lines[2])]
    assert [row["start"] for row in rows] == pytest.approx([0, 10.35, 10.35 + 6.55 + 0.4])
    assert timing.length(script) == pytest.approx(17.3 + 1 / 2.6 + 0.35) and timing.length({"segments": []}) == 0
    assert [timing.clock(seconds) for seconds in (0, 9.9, 65, 125, 600)] == ["0:00", "0:09", "1:05", "2:05", "10:00"]


def test_tokens_are_what_a_caption_lights_up():
    assert timing.tokens("It costs $80, a year.") == ["It", "costs", "$80,", "a", "year."] and timing.tokens("") == []
    assert timing.tokens("曼联“真的”输了，VAR 看了2.5次……") == ["曼", "联", "“真", "的”", "输", "了，", "VAR", " 看", "了", "2.5", "次……"]
    assert timing.tokens("姆巴佩（Mbappé）") == ["姆", "巴", "佩", "（Mbappé）"]


def test_apply_timing_gives_each_line_its_recording(tmp_path):
    def script():
        return {"segments": [{"name": "One", "lines": [{"text": "a"}, {"text": "b"}]}, {"name": "Two", "lines": [{"text": "c"}]}]}
    fresh = script()
    assert timing.apply_timing(tmp_path, fresh) is False and fresh == script()
    saved = [{"speech": n + 0.5, "voice_file": f"voice/{n}.wav", "parts": []} for n in range(3)]
    (tmp_path / "timing.json").write_text(json.dumps({"voice": "pip-en", "lines": saved}), encoding="utf-8")
    assert timing.apply_timing(tmp_path, fresh) is True
    assert [line for segment in fresh["segments"] for line in segment["lines"]] == [{"text": text} | entry for text, entry in zip("abc", saved)]
    fresh["segments"].pop()
    with pytest.raises(ValueError, match="record the voice again"):
        timing.apply_timing(tmp_path, fresh)
