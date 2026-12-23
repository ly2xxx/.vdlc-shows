"""What the voice says for a written line, in English and in Mandarin."""
from types import SimpleNamespace

import pytest

from vdlc_shows import aloud, scripts, timing

LETTERS = {"letters": ["EV", "AWS", "VAR", "FA", "FIA", "ATP", "SEC"], "said": {"SaaS": "sass", "ZIP": "zip", "24/7": "24 7"}}
SHOUTS = {"letters": ["VAR", "NCAA"], "capitals": ["NBA", "UEFA", "US", "OK", "AC"]}


@pytest.mark.parametrize("text, read", [
    ("It is $80.", "It is 80 dollars."), ("$1.5 billion", "1.5 billion dollars"), ("$3.99", "3 dollars 99"), ("£50m", "50 million pounds"),
    ("€20", "20 euros"), ("$1", "1 dollar"), ("$1.00", "1 dollar"), ("$1.05", "1 dollar 5"), ("$2,500", "2,500 dollars"), ("$80/year", "80 dollars a year"),
    ("£50m–£60m", "50 million pounds to 60 million pounds"), ("$5 billionaires", "5 dollars billionaires")])
def test_money_is_said_after_its_amount(text, read):
    assert aloud.speakable(text, {}) == read


@pytest.mark.parametrize("text, read", [
    ("won 2–1", "won 2 to 1"), ("2-3, 2 – 3", "2 to 3, 2 to 3"), ("1,000-2,000", "1,000 to 2,000"), ("10am-2pm", "10am to 2pm"), ("a 4-4-2 on 2026-12-22", "a 4-4-2 on 2026-12-22"),
    ("A 10-year plan, Wi-Fi, GPT-5…", "A 10-year plan, Wi-Fi, GPT-5..."), ("Well – yes — no", "Well, yes, no"), ("Patriots–Chiefs", "Patriots Chiefs")])
def test_a_dash_is_to_only_between_two_numbers(text, read):
    assert aloud.speakable(text, {}) == read


@pytest.mark.parametrize("text, read", [
    ("EVs and AWS", "E Vs and eigh W S"), ("the SEC's EV", "the S E C's E V"), ("FA, FIA, ATP", "F eigh, F I eigh, eigh T P"), ("A VAR check", "A V eigh R check"),
    ("ZIP SaaS 24/7", "zip sass 24 7"), ("ZIPPER, SECOND, FAN and Zip", "ZIPPER, SECOND, FAN and Zip"), ("看VAR回放", "看V eigh R回放"), ("AI, 4K and NOT you", "AI, 4K and NOT you")])
def test_the_shows_abbreviations(text, read):
    assert aloud.speakable(text, LETTERS) == read


@pytest.mark.parametrize("text, read", [
    ("WHAT A GAME", "what A game"), ("I'M DONE, DON’T ASK", "i'm done, don't ask"), ("The NBA's best", "The NBA's best"), ("the NCAA final", "the N C eigh eigh final"),
    ("GIVE US A BREAK", "give us A break"), ("THE US OPEN", "the US open"), ("AC Milan, OK", "AC Milan, OK"), ("THE FANS' CHOICE", "the fans' choice")])
def test_shouts_are_read_in_small_letters_when_the_show_lists_its_capitals(text, read):
    assert aloud.speakable(text, SHOUTS) == read
    assert aloud.speakable("NOT you", {"capitals": []}) == "not you" and aloud.speakable("NOT you", {}) == "NOT you"


def test_a_line_is_cut_where_the_host_breathes():
    assert aloud.sentences("He said “stop.” I did… not. Why?! It costs $3.99 now") == ["He said “stop.”", "I did…", "not.", "Why?!", "It costs $3.99 now"]
    line = "门柱！就是足球界的饮料瓶盖：“谢谢惠顾。”曼联……第20，VAR看过了。"
    said = aloud.sentences(line)
    assert said == ["门柱！", "就是足球界的饮料瓶盖：", "“谢谢惠顾。”", "曼联……", "第20，VAR看过了。"]
    assert sum(len(timing.tokens(sentence)) for sentence in said) == len(timing.tokens(line)) and aloud.sentences(" ") == []


def test_the_breath_after_a_sentence():
    assert [aloud.pause(text) for text in ("One.", "“One!”", "Why?", "Well…", "谢谢惠顾。”", "瓶盖：", "one")] == [0.28, 0.24, 0.32, 0.55, 0.28, 0.22, 0.2]


def test_the_pace_follows_the_mood_and_the_direction():
    def pace(mood="happy", direction="", text="Hello."):
        return aloud.speed({"text": text, "mood": mood, "direction": direction})
    assert set(aloud.SPEED) == set(scripts.MOODS) and pace("deadpan") < pace() < pace("excited")
    assert pace(direction="Slowly.") < pace() < pace(direction="Very fast.") and pace(direction="语速加快", text="你好") > pace(text="你好")
    assert pace("deadpan", "慢慢说", "你好") == 0.88 and pace("deadpan", "slowly") < 0.88   # Mandarin slurs below that
    assert aloud.speed({"text": "Hello."}) == 1.0


def test_figures_in_chinese():
    said = {"223/3就是只出局3个人": "二百二十三比三就是只出局三个人", "4/34": "三十四分之四", "2-3输了": "二比三输了", "1–0": "一比零",
            "赢了2场，输了12场": "赢了两场，输了十二场", "第2场2比0": "第二场二比零", "7分钟": "七分钟", "1936年": "一九三六年"}
    assert {text: aloud.figures(text) for text in said} == said


def test_mandarin_is_read_as_spoken():
    def read(text, **readings):
        return " ".join(syllable for word in aloud.pinyin(text, readings) for syllable in word)
    assert read("一次") == "yi2 ci4" and read("一起") == "yi4 qi3" and read("第一名") == "di4 yi1 ming2"
    assert read("一九三六年") == "yi1 jiu3 san1 liu4 nian2" and read("不错") == "bu2 cuo4" and read("老板") == "lao2 ban3"
    assert read("够不着") == "gou4 bu5 zhao2" and read("争冠", 争冠="zheng1 guan4") == "zheng1 guan4"
    assert read("看不见", 看不见="kan4 bu5 jian4") == "kan4 bu5 jian4"   # a reading is kept as the show wrote it


def test_latin_letters_inside_mandarin_are_read_as_english():
    seen = []
    tokenizer = SimpleNamespace(vocab={}, phonemize=lambda text, accent: seen.append((text, accent)) or "")
    read = aloud.mandarin(tokenizer, LETTERS)
    read("看VAR回放")
    read("NBA")
    assert seen == [("V eigh R", "en-us"), ("NBA", "en-us")]


def test_a_sound_the_model_does_not_know_is_said(capsys):
    aloud.mandarin(SimpleNamespace(vocab={}, phonemize=lambda text, accent: ""), {})("你好")
    assert "[warn] no sound for" in capsys.readouterr().err
