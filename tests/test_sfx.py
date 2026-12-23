"""The sounds of the room."""
import numpy as np
import pytest

from vdlc_shows import sfx, timing


@pytest.mark.parametrize("beat", [*timing.BEATS, "audience laughs", "big laugh", "groans, then laughs", "A sad Trombone"])
def test_every_beat_has_its_sound(beat):
    sound = sfx.cue(beat, timing.beat_seconds(beat))
    assert sound.dtype == np.float32 and sound.ndim == 1 and np.isfinite(sound).all()
    assert 0.2 < np.abs(sound).max() < 1 and 0.5 < len(sound) / sfx.RATE < 3
    assert np.array_equal(sound, sfx.cue(beat, timing.beat_seconds(beat)))   # the same every time


def test_a_beat_without_a_sound_is_silent():
    assert sfx.cue("not a cue", 1.0) is None and sfx.cue("", 0.0) is None and sfx.cue("观众大笑", 1.0) is None


def test_different_beats_sound_different():
    sounds = [sfx.cue(beat, 1.2) for beat in timing.BEATS if beat not in ("applause", "roar")]   # a cheer has both
    assert all(len(a) != len(b) or not np.allclose(a, b) for i, a in enumerate(sounds) for b in sounds[:i])


def test_a_groan_can_turn_into_a_laugh():
    both, groan = sfx.cue("groans, then laughs", 1.6), sfx.cue("groans", 1.6)
    assert len(both) == len(groan) + round(0.9 * sfx.RATE) and np.abs(both[len(groan):]).max() > 0.3


def test_a_big_laugh_is_louder():
    assert np.abs(sfx.cue("big laugh", 2.2)).max() > np.abs(sfx.cue("audience laughs", 1.6)).max()


@pytest.mark.parametrize("samples", [0, 1, 137, 24001])
def test_the_quiet_of_the_room_has_exactly_this_many_samples(samples):
    assert sfx.RATE == 24000 and sfx.room_tone(samples).shape == (samples,)
