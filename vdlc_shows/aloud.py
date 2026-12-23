"""What the voice says for a written line: money, scores and abbreviations in English, and Mandarin's sounds and tones.

The captions keep the script's own words. `words` is the show's [aloud] table: "letters" are read one by one, "said" as something
else, and with "capitals" any other word in capitals is a shout, read in small letters. "readings" are Chinese words the
dictionary reads wrongly.
"""
from __future__ import annotations

import re
import sys
from collections.abc import Callable

from .timing import CJK

SPEED = {"excited": 1.04, "shock": 0.98, "happy": 0.98, "deadpan": 0.88}
PAUSE = {".": 0.28, "!": 0.24, "?": 0.32, "…": 0.55, "。": 0.28, "！": 0.24, "？": 0.32, "：": 0.22}   # the breath after a sentence
QUOTES = "'\"”’)）》」』"
MONEY = {"$": ("dollar", "dollars"), "£": ("pound", "pounds"), "€": ("euro", "euros")}
SIZES = {"k": "thousand", "m": "million", "mn": "million", "b": "billion", "bn": "billion", "t": "trillion", "tn": "trillion"}
# A character with two readings, where the dictionary takes the wrong one.
READINGS = {"够不着": "gou4 bu5 zhao2", "睡不着": "shui4 bu5 zhao2", "看得见": "kan4 de5 jian4", "待的时间": "dai1 de5 shi2 jian1", "补觉": "bu3 jiao4",
            "一脚": "yi4 jiao3", "两场": "liang2 chang3"}
DIGITS = "零〇一二三四五六七八九十百千万"


def sentences(text: str) -> list[str]:
    """The line cut where the host takes a breath: after . ! ? and the dramatic …, in Chinese also after ：, the beat before a punchline."""
    if CJK.search(text):
        return [part for part in re.findall(rf"[^。！？：…]+(?:[。！？：…]+[{QUOTES}]*)?", text.strip()) if part.strip()]
    return [part for part in re.split(rf"(?<=[.!?…])\s+|(?<=[.!?…][{QUOTES}])\s+", text.strip()) if part]


def pause(sentence: str) -> float:
    return PAUSE.get(sentence.rstrip(QUOTES)[-1:], 0.2)


def speed(line: dict) -> float:
    """The pace of a line, from its mood and its stage direction."""
    pace, how = SPEED.get(line.get("mood"), 1.0), line.get("direction", "").casefold()
    pace *= 1.15 if re.search("fast|语速(加|很)?快", how) else 1.0
    pace *= 0.9 if re.search("slow|放慢|慢慢", how) else 1.0
    return round(max(pace, 0.88) if CJK.search(line["text"]) else pace, 2)   # Mandarin slurs when it is slower than this


# ---------------------------------------------------------------- English

def _money(m: re.Match) -> str:
    """"$80" as "80 dollars": the voice says the sign first."""
    one, many = MONEY[m["sign"]]
    size = (m["word"] or "").strip().casefold()
    size = SIZES.get(size, size)
    if size:
        return f"{m['whole']}{m['part'] or ''} {size} {many}"
    if m["part"] and len(m["part"]) == 3:   # $3.99
        cents = int(m["part"][1:])
        return f"{m['whole']} {one if m['whole'] == '1' else many}{f' {cents}' if cents else ''}"
    return f"{m['whole']}{m['part'] or ''} {one if m['whole'] == '1' and not m['part'] else many}"


def _abbreviations(text: str, words: dict) -> str:
    """Not with \\b: a Chinese character counts as a letter there."""
    for written, said in words.get("said", {}).items():
        text = re.sub(rf"(?<![A-Za-z0-9/]){re.escape(written)}(?![A-Za-z0-9/])", lambda m, said=said: said, text)
    letters = "|".join(map(re.escape, words.get("letters", [])))
    return re.sub(rf"(?<![A-Za-z0-9])({letters})(s?)(?![A-Za-z0-9])", lambda m: " ".join("eigh" if c == "A" else c for c in m[1]) + m[2], text) if letters else text


def _quieter(text: str, capitals: list[str]) -> str:
    """Shouted words in small letters, so that they aren't spelled out."""
    def word(m: re.Match) -> str:
        shouted = m[0] == "US" and re.search(r"\b(?!THE\b)[A-Z]{2,} $", text[:m.start()])   # GIVE US A BREAK, but THE US OPEN
        return m[0] if len(m[0]) == 1 or m[0] in capitals and not shouted else m[0].lower()
    return re.sub(r"\b[A-Z]+(?:'[A-Z]+)*\b", word, text)


def speakable(text: str, words: dict) -> str:
    """What the voice should read, so that it sounds like the text."""
    text = _abbreviations(text.replace("…", "...").replace("’", "'"), words)
    text = re.sub(r"(?<![\d-])(\d[\d.,]*[a-z%]{0,2}) ?[–-] ?(?=[$£€]?\d[\d.,]*(?![\d.,]*-\d))", r"\1 to ", text, flags=re.I)   # 2-1, £50m–£60m, but 4-4-2 and 2026-12-22 as they are
    text = re.sub(r"(?P<sign>[$£€])(?P<whole>\d[\d,]*)(?P<part>\.\d+)?(?P<word> ?(?:thousand|million|billion|trillion)\b|(?:[kmbt]|mn|bn|tn)\b)?",
                  _money, text, flags=re.I)
    text = re.sub(r"(?<=[a-z])/(?=(?:day|week|month|year)\b)", " a ", text)   # $80/year
    text = re.sub(r"\s*—\s*|\s+[–-]\s+", ", ", text).replace("–", " ")   # a breath, or two names together
    return _quieter(text, words["capitals"]) if "capitals" in words else text


# ---------------------------------------------------------------- Mandarin

def figures(text: str) -> str:
    """Figures as a Chinese speaker says them: a score 2-3 or 223/3 is 比 (4/34 stays a fraction), and 2场 is 两场."""
    import cn2an

    def score(m: re.Match) -> str:
        a, sign, b = m.groups()
        return m[0] if sign == "/" and int(a) <= int(b) else f"{a}比{b}"
    text = re.sub(r"(?<![\d./–-])(\d{1,3})([-–/])(\d{1,3})(?![\d./%–-])", score, text)
    text = re.sub(r"(?<![\d.第比/–-])2(?=(?:分(?!之)|[场球个支次年轮周天位名座胜平负]))", "两", text)
    return cn2an.transform(text, "an2cn")


def pinyin(text: str, readings: dict[str, str]) -> list[list[str]]:
    """Each word's syllables with their tones as they are spoken, not as the dictionary has them: third tones in a row (老板),
    and 一 and 不, which change with the syllable after them (一次, 不错)."""
    import jieba
    from pypinyin import Style, lazy_pinyin
    jieba.setLogLevel(40)
    readings = READINGS | readings
    for word in readings:
        jieba.add_word(word, 10 ** 7)
    words = [word for word in jieba.lcut(text) if word.strip()]
    out = [readings[word].split() if word in readings else lazy_pinyin(word, style=Style.TONE3, neutral_tone_with_five=True) for word in words]
    places = [(i, j) for i, syllables in enumerate(out) for j in range(len(syllables))]
    characters = "".join(words)
    if len(characters) != len(places):
        return out
    for syllables in out:   # two third tones in one word: the first becomes a second
        for j in range(len(syllables) - 1):
            if syllables[j].endswith("3") and syllables[j + 1].endswith("3"):
                syllables[j] = syllables[j][:-1] + "2"
    for n, (i, j) in enumerate(places):   # 第一 keeps its first tone
        if characters[n] == "一" and n and characters[n - 1] == "第":
            out[i][j] = "yi1"
    for n, (i, j) in enumerate(places[:-1]):
        if words[i] in readings:
            continue
        after = places[n + 1]
        tone = out[after[0]][after[1]][-1]
        if characters[n] == "不" and tone == "4":
            out[i][j] = "bu2"
        elif characters[n] == "一" and characters[n + 1] not in DIGITS and (n == 0 or characters[n - 1] not in DIGITS + "第"):
            out[i][j] = "yi2" if tone == "4" else "yi4"
    return out


def mandarin(tokenizer, words: dict) -> Callable[[str], str]:
    """A function from Chinese text to the model's sounds. Latin letters (VAR, B费) are read as in English."""
    import warnings
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    from misaki.zh import ZHG2P
    known = set(tokenizer.vocab)

    def sounds(text: str) -> str:
        text = ZHG2P.map_punctuation(figures(re.sub(r"[“”‘’《》（）()·]", "", text).replace("…", "。")))
        out = ""
        for run in re.findall(r"[\u4e00-\u9fff]+|[A-Za-z][A-Za-z' ]*|[^\u4e00-\u9fffA-Za-z]+", text):
            if CJK.match(run):
                out += " ".join("".join(ZHG2P.py2ipa(s) for s in word) for word in pinyin(run, words.get("readings", {}))).replace(chr(815), "")
            elif run[0].isalpha():
                out += tokenizer.phonemize(_abbreviations(run.strip(), words), "en-us") + " "
            else:
                out += run
        lost = {c for c in out if c not in known}
        if lost:
            print(f"[warn] no sound for {' '.join(sorted(lost))} in {text!r}", file=sys.stderr)
        return re.sub(r"(\. )+", ". ", out)
    return sounds
