"""The numbers in a text, in figures, in English words or in Chinese numerals, so that a script can be held to its facts.

Inside the package only: import it as `from . import numbers`, or it hides Python's own module.
"""
from __future__ import annotations

import re

FREE = {0, 1, 2, 3}   # small counts ("one story", "two users") need no source
SMALL = {word: value for value, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {word: 10 * value for value, word in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
ORDINALS = {word: value for value, word in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth "
    "sixteenth seventeenth eighteenth nineteenth twentieth".split(), 1)}
ORDINALS |= {word[:-1] + "ieth": value for word, value in TENS.items()}
WORDS = SMALL | TENS | ORDINALS
SCALES = {"hundred": 100, "thousand": 10**3, "million": 10**6, "billion": 10**9, "trillion": 10**12}
SHORT = {"k": 10**3, "m": 10**6, "mn": 10**6, "bn": 10**9, "tn": 10**12}
FIGURE = re.compile(r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
                    r"(?:[ -]?(hundred|thousand|million|billion|trillion|bn|tn)\b|(k|mn|m)\b)?", re.I)   # 4K, £50m, $1.2 billion
CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNITS = {"十": 10, "百": 100, "千": 1000}
CN_BIG = {"万": 10**4, "亿": 10**8}
CN_NUMERAL = "[零〇一二两三四五六七八九十百千]+"
CN_RUN = re.compile(f"{CN_NUMERAL}(?:[万亿]{CN_NUMERAL}|[万亿])*")
CN_MIXED = re.compile(r"(?:\d[\d,]*(?:\.\d+)?[百千]?[万亿]?)+")   # 1亿5000万, 3万5, 5千万
CN_POINT = re.compile(f"({CN_NUMERAL})点([零〇一二三四五六七八九]+)(?![零〇一二两三四五六七八九十百千分刻])")   # 两点五 is 2.5; 八点四十 is a time
CN_CLOCK = re.compile(f"((?:凌晨|清晨|早上|早晨|上午|中午|下午|傍晚|晚上|夜里|半夜|深夜){CN_NUMERAL})点")
CN_TENTH = re.compile(f"({CN_NUMERAL}点一)(?![零〇一二两三四五六七八九十百千分刻])")   # 三点一个人 is "at three, one person", or 3.1
CN_SAYINGS = re.compile(r"差一点|百分之|双十[一二]|乱七八糟|七上八下|四面八方|五花八门|五湖四海|八卦|万一|千万(?=别|不|要)"
                        r"|(?<![\d零〇一二两三四五六七八九十百千几半])(?:周|星期|礼拜)[一二三四五六](?![场次轮局个])")   # not counts (百分之五十 is 50)
DIGIT = "|".join(list(SMALL)[:10])
COUNT = rf"(?:{'|'.join(TENS)})(?:[ -](?:{DIGIT}))?|{'|'.join(SMALL)}"
BIG = "hundred|thousand|million|billion|trillion"
POINT = re.compile(rf"\b({COUNT}) point ((?:{DIGIT})(?: (?:{DIGIT}))*)\b", re.I)   # two point five
HALF = re.compile(rf"\b({COUNT}) and a half(?= (?:{BIG})\b)", re.I)                # seven and a half million
PART = re.compile(rf"\b(half|quarter of) an? (?=(?:{BIG})\b)", re.I)               # half a million


def _number(value: float) -> int | float:
    value = round(value, 6)
    return int(value) if float(value).is_integer() else value


def _after(unit: int, low: str) -> int:
    """What follows 万 or 亿: a digit alone counts the next unit down, so 三万五 is 35000."""
    return 0 if not low else CN_DIGITS[low] * unit // 10 if low in CN_DIGITS else _chinese(low)


def _chinese(run: str) -> int:
    """十三 is 13, 二十 is 20, 一九三六 (a year read digit by digit) is 1936, 一百八 is 180, 一百零八 is 108, 三亿五千万 is 350000000."""
    for unit in ("亿", "万"):
        if unit in run:
            high, low = run.split(unit, 1)
            return _chinese(high) * CN_BIG[unit] + _after(CN_BIG[unit], low)
    if not any(ch in CN_UNITS for ch in run):
        return int("".join(str(CN_DIGITS[ch]) for ch in run))
    total, digit = 0, None
    for ch in run:
        if ch in CN_UNITS:
            total += (1 if digit is None else digit) * CN_UNITS[ch]
            digit = None
        else:
            digit = CN_DIGITS[ch]
    return total + (digit or 0) * (CN_UNITS[run[-2]] // 10 if len(run) > 1 and run[-2] in CN_UNITS else 1)


def _mixed(match: re.Match) -> str:
    """Figures with Chinese units as one figure: 1亿5000万 is 150000000, and 3万5 is 35000."""
    if not re.search("[百千万亿]", match[0]):
        return match[0]
    total, unit = 0.0, 1
    for figure, small, big in re.findall(r"(\d[\d,]*(?:\.\d+)?)([百千]?)([万亿]?)", match[0]):
        scale = CN_UNITS.get(small, 1) * CN_BIG.get(big, 1)
        total += float(figure.replace(",", "")) * (unit / 10 if scale == 1 and len(figure) == 1 and unit > 1 else scale)
        unit = CN_BIG.get(big) or CN_UNITS.get(small, 1)
    return f" {_number(total)} "


def _in_figures(text: str) -> str:
    """The text with every Chinese amount in figures. 七八个 is "seven or eight", not 78."""
    text = CN_CLOCK.sub(r"\1 点 ", CN_MIXED.sub(_mixed, CN_SAYINGS.sub(" ", text)))
    text = CN_TENTH.sub(lambda m: m[1].replace("点", " 点 "), text)
    text = CN_MIXED.sub(_mixed, CN_POINT.sub(lambda m: f"{_chinese(m[1])}.{''.join(str(CN_DIGITS[ch]) for ch in m[2])}", text))
    return CN_RUN.sub(lambda m: f" {' '.join(str(CN_DIGITS[ch]) for ch in m[0])} " if len(m[0]) == 2 and all(ch in CN_DIGITS for ch in m[0])
                      else f" {_chinese(m[0])} ", text)


def _in_words(text: str) -> set[int]:
    """Whole amounts in words: "two hundred thousand", "a hundred and five", "ninety-ninth", and a year said in two halves."""
    out: set[int] = set()
    total, value, previous = 0, None, ""   # total: the thousands and millions so far; value: the part being read
    words = re.findall(r"[a-z]+|[^\sa-z]", text.lower().replace("-", " "))
    for word, following in zip(words, [*words[1:], ""]):
        if word in ("hundredth", "thousandth", "millionth", "billionth", "trillionth"):
            word, value = word[:-2], value or 1
        found = WORDS.get(word)
        if word in SCALES and (value or previous == "a"):   # "a hundred", but not "hundreds of users"
            value = (value or 1) * SCALES[word]
            if word != "hundred":
                total, value = total + value, None
        elif word == "and" and previous in SCALES and (total or value) and following in WORDS:
            pass   # "a hundred and five" is one number
        elif found is None:
            if value is not None or total:
                out.add(total + (value or 0))
            total, value = 0, None
        elif value is None:
            value = found
        elif value >= 100 and value % 100 == 0 or value >= 20 and value % 10 == 0 and found < 10:
            value += found
        elif 10 <= value < 100 and found >= 10:   # nineteen thirty-six
            value = value * 100 + found
        else:
            out.add(total + value)
            total, value = 0, found
        previous = word
    return out | ({total + (value or 0)} if value is not None or total else set())


def _read(text: str) -> tuple[set[int | float], list[tuple[int | float, int | float]]]:
    """Every number, and the (written, scaled) pairs: 4K may be 4,000 jobs or a screen, 50m a sum or a distance."""
    def decimal(match: re.Match) -> str:
        whole = max(_in_words(match[1]))
        return f"{whole}.{''.join(str(SMALL[digit]) for digit in match[2].lower().split())}" if match.re is POINT else f"{whole}.5"

    text = HALF.sub(decimal, POINT.sub(decimal, text))
    found, pairs = set(), []

    def part(match: re.Match) -> str:   # half a million: only the amount, there is no written figure
        share = 0.5 if match[1].lower() == "half" else 0.25
        found.add(_number(share * SCALES[match[2].lower()]))
        return " # "

    text = re.sub(PART.pattern + rf"({BIG})\b", part, text, flags=re.I)
    for figure, long, short in FIGURE.findall(text):
        written, scale = _number(float(figure.replace(",", ""))), (long or short).lower()
        found.add(written)
        if scale:
            pairs.append((written, _number(written * (SCALES | SHORT)[scale])))
            found.add(pairs[-1][1])
    return found | _in_words(FIGURE.sub(" # ", text)), pairs


def numbers(text: str) -> set[int | float]:
    """Every amount in the text, in figures or in words. "4K" and "50m" count both as written and scaled."""
    return _read(_in_figures(text))[0]


def invented(text: str, known: set[int | float]) -> list[int | float]:
    """The numbers the facts don't have. 三点一个 may be a time or 3.1, so it passes if either is known."""
    return min((_unknown(_in_figures(reading), known) for reading in (text, CN_TENTH.sub(r"\1零", text))), key=len)


def _unknown(text: str, known: set[int | float]) -> list[int | float]:
    """"4K" is fine when 4,000 is known: its 4 is not a number of its own."""
    found, pairs = _read(text)
    unknown = found - known - FREE
    covered = {written for written, scaled in pairs if scaled in known}
    bare = _read(FIGURE.sub(lambda m: " # " if m[2] or m[3] else m[0], text))[0]   # the same figure on its own still counts
    return sorted(unknown - (covered - bare))
