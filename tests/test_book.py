"""The script book: script.md, the PDF, the cover, and the episodes it refuses."""
import copy
import json
from pathlib import Path

import pytest
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics

from vdlc_shows import book, settings, timing
from vdlc_shows.__main__ import main

SCRIPT = {"lang": "en", "title": "The Free Printer", "logline": "A printer wants a word.", "end_card": ["Would you print?", "Yes or no"], "segments": [
    {"name": "The printer", "hook": "It is free. Run.", "card": {"type": "stat", "big": "$0", "label": "until the ink"},
     "lines": [{"text": "A printer is free this week.", "mood": "happy", "direction": "Taps the microphone.", "beat": "audience laughs"},
               {"text": "I have read what the ink costs.", "mood": "deadpan"}]},
    {"name": "The ink", "hook": "The ink has opinions", "card": {"type": "score", "away": {"name": "Printer", "score": 0}, "home": {"name": "Ink", "score": 3}},
     "lines": [{"text": "It asked me for a subscription!", "mood": "shock", "beat": "crowd gasps"}]}]}
ZH = {"lang": "zh", "title": "免费打印机", "logline": "打印机有话要说。", "end_card": ["你会打印吗？"], "adapted_from": "episode-1",
      "adaptation": [{"en": "A printer is free this week.", "zh": "这周打印机免费。", "why": "直译就好笑。"}, {"en": "a | b", "zh": "甲", "why": "乙"}],
      "segments": [{"name": "打印机", "hook": "免费的", "card": {"type": "list", "title": "清单", "items": ["墨水", "纸"]},
                    "lines": [{"text": "这周打印机免费。", "mood": "happy", "direction": "敲敲话筒", "beat": "big laugh"}]}]}
FACTS = {"fetched": "2026-12-22T13:08Z", "rule": "Only these.", "source": "Test Wire.", "story": {"title": "A printer"}, "sources": [{"title": "Free printer needs ink", "url": "https://example.com/printer"}],
         "sections": [{"title": "Test Wire: Free printer needs ink (2026-12-21)", "lines": ["The printer is free.", "The ink is not."]},
                      {"title": "Test Wire: Ink prices (2026-12-20)", "lines": ["Ink costs more than perfume."]}]}
TIMES = {"voice": "pip-en", "lines": [{"speech": 4.0, "voice_file": f"voice/{i}.wav", "parts": []} for i in range(3)]}
BOOK = {"script.md", "test-night-episode-1.pdf", "cover.jpg"}

pytestmark = pytest.mark.usefixtures("fonts")


@pytest.fixture
def show(folder):
    return settings.load(folder)


@pytest.fixture
def episode(tmp_path):
    def write(script=SCRIPT, facts=FACTS, times=None):
        """An episode's folder with these files. A str is written as it is, and None leaves the file out."""
        folder = tmp_path / "episode-1"
        folder.mkdir()
        for name, value in (("script", script), ("facts", facts), ("timing", times)):
            if value is not None:
                (folder / f"{name}.json").write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        return folder
    return write


def files(folder: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in folder.iterdir()}


@pytest.fixture
def pages(monkeypatch):
    """What the PDF shows: a list of (text, x, y, width) for every page, and ("PICTURE", x, y, width, height)."""
    out = [[]]
    for name in ("drawString", "drawRightString"):
        def draw(self, x, y, text, *args, real=getattr(book.canvas.Canvas, name), right=name == "drawRightString", **more):
            width = pdfmetrics.stringWidth(text, self._fontname, self._fontsize)
            out[-1].append((text, x - width if right else x, y, width))
            return real(self, x, y, text, *args, **more)
        monkeypatch.setattr(book.canvas.Canvas, name, draw)
    def picture(self, image, x, y, width, height, real=book.canvas.Canvas.drawImage):
        out[-1].append(("PICTURE", x, y, width, height))
        return real(self, image, x, y, width, height)
    monkeypatch.setattr(book.canvas.Canvas, "drawImage", picture)
    monkeypatch.setattr(book.canvas.Canvas, "showPage", lambda self, real=book.canvas.Canvas.showPage: (out.append([]), real(self))[1])
    return out


def said(page) -> str:
    return " ".join(text for text, *_ in page)


def test_make_writes_the_three_files_and_gives_the_pages(show, episode):
    folder = episode()
    before = files(folder)
    out, pages = book.make(show, folder)
    after = files(folder)
    assert out == folder / "test-night-episode-1.pdf" and set(after) == set(before) | BOOK and pages == 5
    assert after[out.name].startswith(b"%PDF") and after["script.json"] == before["script.json"]
    with Image.open(folder / "cover.jpg") as cover:
        assert (cover.format, cover.size) == ("JPEG", (64, 36))


def test_the_stage_may_draw_its_own_cover(show, episode, monkeypatch):
    monkeypatch.setattr(show.module("stage").Show, "cover", lambda self: Image.new("RGB", (128, 72)), raising=False)
    folder = episode()
    book.make(show, folder)
    with Image.open(folder / "cover.jpg") as cover:
        assert cover.size == (128, 72)


def test_the_title_the_host_a_segment_and_the_facts(show, episode, pages):
    folder = episode()
    book.make(show, folder)
    text = (folder / "script.md").read_text(encoding="utf-8")
    title, host, first, second, facts = (said(page) for page in pages if page)
    assert [page.count("PICTURE") for page in (title, host, first, second, facts)] == [1, 1, 1, 1, 0]
    for shown in (text, title):
        assert all(part in shown for part in ("Test Night", "The Free Printer", "A printer wants a word.", "in 2 segments", "Times are estimated.", "Pip is made up. Test Wire."))
    for shown in (text, host):
        assert all(part in shown for part in ("The host: Pip", "Who Pip is", "A kettle repairer who talks back."))
    second_line = timing.clock(timing.timeline(SCRIPT)[1]["start"])
    for part in ("1. The printer", "It is free. Run.", "HOOK:", "Card: $0. until the ink", "A printer is free this week.", "(Taps the microphone.)", "[audience laughs]", second_line):
        assert part in first and part in text
    assert title.startswith("Test Night The Free Printer A printer wants a word.")
    times = {text: y for text, _, y, *_ in pages[2]}
    assert times["0:00"] == pytest.approx(times["Pip, happy"], abs=1) and times[second_line] == pytest.approx(times["Pip, deadpan"], abs=1)
    middle = f"0:00 to {timing.clock(timing.timeline(SCRIPT)[1]['start'] + timing.timeline(SCRIPT)[1]['seconds'])}"
    assert middle in first and f"## 1. The printer ({middle})" in text and "Fact sheet" in facts
    assert "Pip, happy" in first and "Pip, deadpan" in first and "**Pip** (happy, 0:00): A printer" in text
    assert all(part in second and part in text for part in ("2. The ink", "Printer: 0. Ink: 3", "[crowd gasps]", "Would you print? / Yes or no")) and "End card" not in first
    for part in ("Read from the feeds at 2026-12-22T13:08Z.", "https://example.com/printer", *(text for section in FACTS["sections"] for text in (section["title"], *section["lines"]))):
        assert part in facts and part in text
    order = [text.index(part) for part in ("A printer wants a word.", "## The host", "## 1. The printer", "## 2. The ink", "## Fact sheet")]
    assert order == sorted(order) and "episode-1" in facts and facts.endswith(" 5")


def test_a_chinese_book_has_its_own_words_and_the_notes_of_the_adaptation(show, episode, pages, monkeypatch):
    monkeypatch.setattr(book, "drawable", lambda text, files: text)   # the test's fonts have no Chinese
    folder = episode(ZH)
    assert book.make(show, folder)[1] == 5
    text = (folder / "script.md").read_text(encoding="utf-8")
    assert all(part in text for part in ("# 测试之夜: 免费打印机", "主持：皮普", "1 段", "时间码是估算的", "## 改编说明", "| A printer is free this week. | 这周打印机免费。 | 直译就好笑。 |", "| a \\| b | 甲 | 乙 |",
                                         "*屏幕：清单. 墨水; 纸*", "**皮普** (开心, 0:00): 这周打印机免费。", "*[全场爆笑]*", "以下是新闻的英文原文", "The printer is free."))
    assert "Times are" not in text and "Fact sheet" not in text
    title, host, notes, segment, facts = (said(page) for page in pages if page)
    assert "主持人：皮普" in host and all(part in notes for part in ("改编说明", "同一个事实，换成中国观众一听就懂的笑点。", "英文版", "中文版", "为什么", "这周打印机免费。"))
    assert "皮普（开心）" in segment and "以下是新闻的英文原文" in facts and "事实核对表" in facts


def test_an_episode_written_in_chinese_has_no_adaptation_page(show, episode):
    folder = episode({key: value for key, value in ZH.items() if not key.startswith("adapt")})
    assert book.make(show, folder)[1] == 4 and "改编" not in (folder / "script.md").read_text(encoding="utf-8")


def test_recorded_times_are_used_and_named(show, episode, pages):
    folder = episode(times=TIMES)
    book.make(show, folder)
    text = (folder / "script.md").read_text(encoding="utf-8")
    assert "Times are recorded." in text and "Times are recorded." in said(pages[0]) and "estimated" not in text
    assert f"(deadpan, {timing.clock(4.0 + timing.BREATH + timing.beat_seconds('audience laughs'))})" in text


def test_the_show_can_name_the_voice_and_describe_its_cards(folder, episode):
    toml = folder / "show.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace('hook = "HOOK: "', 'recorded = "In the voice {voice}."'), encoding="utf-8")
    with (folder / "checks.py").open("a", encoding="utf-8") as file:
        file.write('\n\ndef describe(card, language):\n    return f"{language} card of {card[\'type\']}"\n')
    made = episode(times=TIMES)
    book.make(settings.load(folder), made)
    text = (made / "script.md").read_text(encoding="utf-8")
    assert "In the voice pip-en." in text and "*Card: en card of stat*" in text and "**Hook:** It is free." in text


def test_an_unknown_or_missing_language_is_the_shows_main_one(show, episode):
    folder = episode({key: value for key, value in SCRIPT.items() if key != "lang"})
    book.make(show, folder)
    assert "## Fact sheet" in (folder / "script.md").read_text(encoding="utf-8")


def test_facts_without_a_time_or_addresses(show, episode):
    folder = episode(facts={"sections": FACTS["sections"]})
    book.make(show, folder)
    text = (folder / "script.md").read_text(encoding="utf-8")
    assert "Read from" not in text and "<" not in text and "Ink costs more than perfume." in text


BAD = [({"script": None}, "script.json"), ({"script": "{not json"}, "script.json"), ({"script": {}}, "it needs segments"), ({"script": {"segments": {}}}, "it needs segments"), ({"script": "[1]"}, "script.json"),
       ({"script": SCRIPT | {"segments": []}}, "has no segments"), ({"script": SCRIPT | {"segments": [{"name": "No card"}]}}, "shape"), ({"script": SCRIPT | {"segments": ["text"]}}, "shape"),
       ({"script": SCRIPT | {"adaptation": [{"en": "a"}]}}, "shape"), ({"script": {"segments": SCRIPT["segments"]}}, "shape"), ({"facts": None}, "facts.json"), ({"facts": "{"}, "facts.json"),
       ({"facts": {"sources": []}}, "it needs sections"), ({"facts": FACTS | {"sections": ["text"]}}, "shape"), ({"times": TIMES | {"lines": TIMES["lines"][:2]}}, "timing.json"), ({"times": "{"}, "timing.json"), ({"times": [1, 2, 3]}, "shape")]


@pytest.mark.parametrize("change, message", BAD)
def test_a_bad_episode_is_refused_without_a_file(show, episode, change, message):
    folder = episode(**change)
    before = files(folder)
    with pytest.raises(ValueError, match=message):
        book.make(show, folder)
    assert files(folder) == before


def test_an_episode_that_is_refused_keeps_its_last_book(show, episode, monkeypatch):
    folder = episode()
    book.make(show, folder)
    before = files(folder)
    monkeypatch.setattr(show.module("stage").Show, "stills", lambda self: [])
    with pytest.raises(ValueError, match="the stage gave 0 stills for 2 segments"):
        book.make(show, folder)
    assert files(folder) == before


def test_a_missing_font_says_what_to_install(show, episode, monkeypatch):
    folder = episode()
    before = files(folder)
    monkeypatch.setattr(book, "FONTS", {"en": ("/nowhere/a.ttf", "/nowhere/b.ttf")})
    with pytest.raises(OSError, match="/nowhere/a.ttf is missing: install fonts-dejavu-core"):
        book.make(show, folder)
    assert files(folder) == before


def test_a_long_segment_goes_on_at_a_line(show, episode, pages):
    script = copy.deepcopy(SCRIPT)
    script["segments"][0]["lines"] = [{"text": f"Line {i} begins here, " + "goes on, " * 14 + f"and line {i} is over.", "mood": "happy", "direction": f"Act {i}.", "beat": "audience laughs"} for i in range(24)]
    book.make(show, episode(script))
    mine = [said(page) for page in pages if page and "1. The printer" in said(page)]
    assert len(mine) > 1 and all("1. The printer (continued)" in page and "(continued) (continued)" not in page for page in mine[1:])
    for i in range(24):   # what the host acts out, the words and the sound are on one page
        assert sum(f"(Act {i}.)" in page and f"Line {i} begins" in page and f"line {i} is over." in page for page in mine) == 1
    assert sum(page.count("[audience laughs]") for page in mine) == 24


@pytest.mark.parametrize("letter", ["W", "话"])
def test_nothing_runs_off_a_page_or_over_another_text(show, episode, pages, monkeypatch, letter):
    monkeypatch.setattr(book, "drawable", lambda text, files: text)   # the test's fonts have no Chinese: a missing letter is as wide as any
    script, facts = copy.deepcopy(ZH), copy.deepcopy(FACTS)
    script["title"] = script["segments"][0]["name"] = letter * 90
    script["segments"][0]["lines"][0] |= {"text": letter * 400, "direction": letter * 200}
    script["adaptation"] += [{"en": "word " * 40, "zh": letter * 60, "why": letter * 50}] * 12 + [{"en": letter * 4000, "zh": letter, "why": letter}]
    facts["sources"][0]["url"] = "https://example.com/" + "w" * 300
    facts["sections"][0]["lines"] = ["word " * 60] * 60
    _, count = book.make(show, episode(script, facts))
    margin, millimetre = 18 * book.mm, book.mm
    parts = [part for page in pages for part in page if part[0] != "PICTURE"]
    assert count == len([page for page in pages if page]) > 9
    assert all(x >= margin - 0.1 and x + width <= A4[0] - margin + 0.1 for _, x, _, width in parts) and all(9 * millimetre < y < A4[1] - 15 * millimetre for _, _, y, _ in parts)
    for page in pages:   # no two texts on one line of a page overlap
        words = [part for part in page if part[0] != "PICTURE"]
        for i, (_, x, y, width) in enumerate(words):
            assert not [other for other in words[:i] if abs(other[2] - y) < 2 and x < other[1] + other[3] - 0.1 and other[1] < x + width - 0.1]


def test_a_picture_that_does_not_fit_goes_on_the_next_page(show, episode, pages, monkeypatch):
    monkeypatch.setattr(show.module("stage").Show, "stills", lambda self: [Image.new("RGB", (100, 100))] * 2)
    script = copy.deepcopy(SCRIPT) | {"logline": "word " * 200}
    _, count = book.make(show, episode(script))
    pictures = [(number, *part[1:]) for number, page in enumerate(pages) for part in page if part[0] == "PICTURE"]
    assert count == 6 and [number for number, *_ in pictures] == [1, 2, 3, 4]
    for number, x, y, width, height in pictures:   # on its page, under the heading and with no text over it
        assert y >= 18 * book.mm and y + height <= A4[1] - 18 * book.mm and height / width == pytest.approx(1 if number != 2 else 20 / 64)
        assert not [part for part in pages[number] if part[0] != "PICTURE" and y < part[2] < y + height]


def test_a_source_is_not_named_at_the_foot_of_a_page(show, episode, pages):
    for lines, longer in ((lines, longer) for lines in range(34, 42) for longer in range(4)):
        facts = FACTS | {"sections": [{"title": "First", "lines": ["A fact."] * lines + ["word " * 30] * longer}, {"title": "Second", "lines": ["Another fact."] * 3}]}
        folder = episode(facts=facts)
        pages[:] = [[]]
        book.make(show, folder)
        assert [page for page in pages if "Second" in said(page)] == [page for page in pages if "Another fact." in said(page)]
        for path in folder.iterdir():
            path.unlink()
        folder.rmdir()


def test_a_row_of_the_adaptation_stays_together(show, episode, pages):
    script = ZH | {"adaptation": [{"en": f"start{i} " + "word " * 60 + f"end{i}", "zh": "z", "why": "w"} for i in range(14)]}
    book.make(show, episode(script))
    shown = [said(page) for page in pages]
    assert all(sum(f"start{i} " in page and f"end{i} " in page for page in shown) == 1 for i in range(14))


def test_the_pdf_leaves_out_letters_its_font_lacks_and_the_text_keeps_them(show, episode, pages):
    script = copy.deepcopy(SCRIPT)
    script["segments"][0]["lines"][0]["text"] = "Free 🎉 ink for Šeško\x07 ｆｕｌｌ 中 tonight."
    folder = episode(script)
    book.make(show, folder)
    assert "Free ink for Šeško full tonight." in said(pages[2]) or "Free ink for Sesko full tonight." in said(pages[2])
    assert "Free 🎉 ink for Šeško\x07 ｆｕｌｌ 中 tonight." in (folder / "script.md").read_text(encoding="utf-8")


def test_wrap_breaks_between_words_or_chinese_characters():
    assert book.wrap(len, "one two three", 7) == ["one two", "three"] and book.wrap(len, "a bbbbbbbbbb c", 4) == ["a", "bbbb", "bbbb", "bb c"]
    assert book.wrap(len, "他说，好的 VAR 不行", 4) == ["他说，好", "的", "VAR", "不行"] and book.wrap(len, "", 4) == [] and book.wrap(len, "ab", 0) == ["a", "b"]


REAL = {language: files for language, files in book.FONTS.items()}


@pytest.mark.skipif(not all(Path(file).is_file() for files in REAL.values() for file in files), reason="needs fonts-dejavu-core and fonts-wqy-zenhei")
def test_the_real_fonts_draw_every_word_of_both_books(show, episode, monkeypatch, pages):
    monkeypatch.setattr(book, "FONTS", REAL)
    out, count = book.make(show, episode(ZH))
    text = " ".join(map(said, pages))
    assert count == 5 and out.stat().st_size > 5000 and all(part in text for part in ("测试之夜", "这周打印机免费。", "全场爆笑", "改编说明", "The printer is free."))
    for language, says in book.words.WORDS.items():
        assert [word for word in says.values() if book.drawable(word, REAL[language]) != " ".join(word.split())] == []
    assert book.drawable("Šeško • 7", REAL["zh"]) == "Sesko · 7"


def test_the_book_command(folder, episode, capsys):
    made = episode()
    assert main(["book", "--show", str(folder), "--episode", str(made)]) == 0 and capsys.readouterr().out == "**test-night-episode-1.pdf**: 5 pages\n"
    (made / "facts.json").unlink()
    assert main(["book", "--show", str(folder), "--episode", str(made)]) == 2 and "error: no readable facts.json in " in capsys.readouterr().err
