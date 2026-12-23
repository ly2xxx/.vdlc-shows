"""What the script book says around the script."""
import pytest
from vdlc_shows import timing, words


def test_both_languages_have_the_same_words_with_places_the_book_knows():
    assert set(words.WORDS["en"]) == set(words.WORDS["zh"]) and not [text for says in words.WORDS.values() for text in says.values() if words.places(text)]


def test_only_a_place_with_a_value_is_filled_in():
    assert words.fill("{host}, {mood} at {time} {0}", {"host": "Pip", "mood": "{host}"}) == "Pip, {host} at {time} {0}"
    assert words.places("{host} and {hosts} and {a b} and {}") == ["hosts", "a b", ""]


@pytest.mark.parametrize("sound", timing.BEATS)
def test_every_sound_has_its_chinese_words(sound):
    says = words.reaction(f"A {sound.title()}", "zh")
    assert timing.CJK.search(says) and sound not in says and words.reaction(sound, "en") == sound


def test_the_closest_words_win():
    assert [words.reaction(says, "zh") for says in ("big laugh", "audience laughs", "cheers and applause", "applause", "a cough")] == ["全场爆笑", "观众笑", "欢呼和掌声", "掌声", "a cough"]
