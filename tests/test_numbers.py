"""The numbers a text holds, in figures, in English words and in Chinese numerals."""
from __future__ import annotations

import pytest
from vdlc_shows import numbers


def test_numbers_recognizes_figures_scales_currency_words_ordinals_and_half():
    text = "1,234 and 3.5 for $80, in 4K, £50m, twenty-one, the ninety-ninth, half a million, 2 trillion"
    assert numbers.numbers(text) >= {1234, 3.5, 80, 4, 4000, 50, 50_000_000, 21, 99, 500_000, 2_000_000_000_000}


@pytest.mark.parametrize("text, expected", [
    ("one hundred and five", {105}), ("a hundred users", {100}), ("hundreds of users", set()),
    ("two million three hundred thousand", {2_300_000}), ("twelve trillion", {12 * 10**12}),
    ("nineteen eighty-four", {1984}), ("twenty twenty-six", {2026}), ("nine or ten", {9, 10}),
    ("two point five", {2.5}), ("seven and a half million", {7.5, 7_500_000}), ("a quarter of a billion", {250_000_000}),
    ("the twenty-first, the fortieth and the 22nd", {21, 40, 22}), ("GPT-5", {5}), ("€1.2bn", {1.2, 1_200_000_000}),
    ("4 5", {4, 5}), ("the weight of tennis", set()),
])
def test_numbers_reads_amounts_exactly(text, expected):
    assert numbers.numbers(text) == expected


def test_every_ordinal_to_ninety_ninth_is_read():
    small, tens = list(numbers.SMALL), list(numbers.TENS)
    ordinal = {value: word for word, value in numbers.ORDINALS.items()}
    for value in range(1, 100):
        word = ordinal.get(value) or f"{tens[value // 10 - 2]}-{ordinal[value % 10]}"
        assert numbers.numbers(f"the {word} user") == {value}, word
    assert small[19] == "nineteen" and len(ordinal) == 27


def test_invented_frees_zero_to_three_and_known():
    assert numbers.invented("0 1 2 3 4 5", set()) == [4, 5]
    assert numbers.invented("80 99", {80}) == [99]
    assert numbers.invented("2.5 times faster", set()) == [2.5], "only the whole small counts are free"


def test_a_scaled_figure_needs_only_its_amount():
    assert numbers.invented("1.2 million, or 4K", {1_200_000, 4000}) == []
    assert numbers.invented("4K for 4 users", {4000}) == [4]
    assert numbers.invented("4K", {4}) == [4000]


@pytest.mark.parametrize("text, expected", [
    ("Nineteen thirty-six!", {1936}), ("3-2 after 7 minutes", {2, 3, 7}), ("1,204 runs", {1204}), ("a hundred and eighty", {180}), ("two hundred, three times", {200, 3}),
    ("two thousand and twenty-six", {2026}), ("nineteen point four overs", {19.4}), ("one hundred fans and three dogs", {100, 3}), ("two hundredth", {200}),
    ("a hundred and fiftieth", {150})])
def test_english_amounts(text, expected):
    assert numbers.numbers(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("十三次", {13}), ("三十四分之四", {34, 4}), ("第二十一名", {21}), ("一九三六", {1936}), ("两场", {2}), ("百分之五十", {50}), ("七八个人", {7, 8}),
    ("五万人", {50000}), ("7.5万", {75000}), ("三万五", {35000}), ("两千五", {2500}), ("一百八", {180}), ("一百零八", {108}), ("三亿五千万", {350000000}),
    ("三万零五", {30005}), ("1亿5000万", {150000000}), ("1亿5千万", {150000000}), ("3万5", {35000}), ("1万2000", {12000}), ("5千万", {50000000}), ("3亿", {300000000}),
    ("5万人，2026年", {50000, 2026}), ("场均两点五个", {2.5}), ("两点五万", {25000}), ("八点四十开球", {8, 40}), ("凌晨三点一个人看球", {3, 1}),
    ("晚上八点五个人", {8, 5}), ("差一点三个人", {3}), ("4K 屏幕", {4, 4000}), ("千万别走，乱七八糟，像双十一", set())])
def test_chinese_amounts(text, expected):
    assert numbers.numbers(text) == expected


@pytest.mark.parametrize("text, expected", [("周六晚上", set()), ("上周五", set()), ("星期五", set()), ("礼拜四", set()), ("八卦", set()), ("四面八方", set()),
                                            ("一周五场", {1, 5}), ("五周六场", {5, 6}), ("八个人", {8})])
def test_a_weekday_or_a_saying_is_not_a_count(text, expected):
    assert numbers.numbers(text) == expected


@pytest.mark.parametrize("text", ["Two million fans", "2.5 million", "50m", "三亿五千万"])
def test_whole_amounts_are_whole_numbers(text):
    assert type(max(numbers.numbers(text))) is int


def test_a_chinese_clock_time_is_known_as_a_time_or_as_a_decimal():
    assert numbers.invented("凌晨三点一个人看球。", set()) == []
    assert numbers.invented("场均十点一个篮板。", {10.1}) == [] == numbers.invented("场均十点一个篮板。", {10})
    assert numbers.invented("场均十点一个篮板。", set()) == [10], "neither known"
