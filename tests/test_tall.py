"""The upright picture: where everything stands, what the captions show and when, and how the room and the host are asked for."""
from __future__ import annotations

import pytest
from PIL import Image, ImageChops
from test_short import a_set, clip, show as show
from vdlc_shows import short, tall


@pytest.fixture
def stage(show):
    script = a_set(short=[clip(2, 1, 2), clip(1, 1, 2)])
    script["segments"][1]["lines"][0]["text"] = "My kettle talks back to me in the morning, and it is never wrong about anything. I bought a second one."
    return show.module("stage").Short(short.cut(show, script))


def part(frame, box):
    return frame.crop(box)


def differs(one, other, box):
    return ImageChops.difference(part(one, box), part(other, box)).getbbox() is not None


CAPTIONS = (0, tall.CAPTIONS[0], tall.W, tall.CAPTIONS[1])


def test_it_is_upright_and_as_long_as_the_cut(stage):
    assert stage.frame(0).size == (1080, 1920) and stage.frame(0).mode == "RGB" and stage.duration == pytest.approx(short.length(stage.script)) and stage.duration <= 45
    assert stage.starts == pytest.approx([0.35, stage.rows[2]["start"]])


def test_captions_have_two_lines_that_fit_and_follow_the_voice(stage):
    row = stage.rows[0]
    pages = [[" ".join(row["words"][a:b]) for a, b in page] for page in row["pages"]]
    assert " ".join(line for page in pages for line in page) == row["line"]["text"] and all(len(page) <= 2 for page in pages)
    assert all(stage.font(tall.CAPTION_SIZE).getlength(line) <= tall.CAPTION_WIDTH for page in pages for line in page)
    assert pages[-1][0].startswith("I bought")   # a sentence begins on its own page
    assert len(row["times"]) == len(row["words"]) and row["times"] == sorted(row["times"]) and row["times"][0] == row["start"] and row["times"][-1] < row["start"] + row["speech"]
    first, later = stage.frame(row["start"] + 0.1), stage.frame(row["start"] + 0.9)
    assert differs(first, later, CAPTIONS)


def test_recorded_parts_time_the_words():
    row = {"line": {"parts": [{"words": 1, "start": 0.0, "end": 1.0}, {"words": 2, "start": 3.0, "end": 4.0}]}, "words": ["One.", "Two", "three."], "start": 10.0, "speech": 4.0}
    assert tall._word_times(row)[:2] == [10.0, 13.0] and 13.0 < tall._word_times(row)[2] < 14.0


def test_no_line_has_one_short_word_alone():
    pieces = "one two three four".split()
    assert tall._lines(len, pieces, 14) == [(0, 2), (2, 4)] and tall._lines(len, ["Hi.", "You", "there."], 99) == [(0, 1), (1, 3)]


def test_the_headline_stays_but_a_later_clip_opens_with_its_hook(stage):
    first, second = stage.starts
    assert not differs(stage.frame(first + 0.5), stage.frame(first + 5), tall.BAND)
    assert differs(stage.frame(first + 0.5), stage.frame(second + 0.8), tall.BAND) and not differs(stage.frame(first + 0.5), stage.frame(second + tall.HOOK_SECONDS + 1), tall.BAND)


def test_the_last_seconds_ask_the_question(stage):
    card = (100, tall.CARD[0], 980, tall.CARD[1])
    assert differs(stage.frame(stage.end - 0.2), stage.frame(stage.end + 1.5), card) and stage.frame(stage.duration + 9).size == (1080, 1920)


def test_the_show_draws_with_the_right_times(stage, monkeypatch):
    calls, rooms = [], []
    monkeypatch.setattr(stage, "host", lambda img, t, row, before, speaking, talking: calls.append((row["line"]["text"], before and before["line"]["text"], speaking, talking)))
    monkeypatch.setattr(stage, "room", lambda t, beat, laughing: rooms.append((beat, laughing)) or Image.new("RGB", (1280, 720)))
    stage.mouth = [True] * 2000
    row = stage.rows[1]
    stage.frame(row["start"] + 0.5)
    stage.frame(row["start"] + row["speech"] + 0.5)
    stage.frame(stage.end + 1)
    assert calls[0] == (row["line"]["text"], stage.rows[0]["line"]["text"], True, True) and calls[1][2] is False and calls[2][2:] == (False, False)
    assert rooms[0] == ("", 0.0) and rooms[1] == ("big laugh", 1.6) and rooms[2][0] == "applause" and rooms[2][1] > 0


def test_a_card_is_drawn_larger_and_not_blown_up():
    layer = Image.new("RGB", (300, 300))
    big = tall.Zoomed(layer, 3)
    big.rectangle([10, 10, 20, 20], fill="red")
    big.rounded_rectangle([40, 40, 60, 60], 4, outline="blue", width=2)
    big.line([(70, 70), (90, 70)], fill="white", width=1)
    assert layer.getpixel((30, 30)) == layer.getpixel((60, 60)) == (255, 0, 0) and layer.getpixel((64, 64)) == (0, 0, 0)
    assert layer.getpixel((150, 122)) == (0, 0, 255) and layer.getpixel((240, 210)) == (255, 255, 255)


PAGE = {"type": "calendar", "good": "Checking the table twice", "avoid": "Booking a victory parade"}


def test_the_heading_is_the_uppercase_day():
    assert tall.heading("2027-01-02") == "SATURDAY 2 JANUARY" and tall.heading("2027-12-31") == "FRIDAY 31 DECEMBER"


def test_the_heading_without_a_day():
    assert tall.heading(None) == tall.heading("") == "TODAY'S CALENDAR"


@pytest.fixture
def blocks(stage, monkeypatch):
    """Every text that is fitted into a box, with the box, and drawn all the same."""
    seen, real = [], stage.block
    monkeypatch.setattr(stage, "block", lambda d, text, box, *how, **more: seen.append((text, box)) or real(d, text, box, *how, **more))
    return seen


def closing(stage, **more):
    stage.script = stage.script | more
    return stage.frame(stage.end + 1.5)


def test_the_page_size_and_mode(stage):
    page = stage.page(PAGE, "2027-01-02")
    assert tall.PAGE == (880, 360) == page.size and page.mode == "RGBA" and tall.Short.HEADER == (190, 44, 44)


def test_a_30_letter_text_stays_inside_the_page(stage, blocks):
    long = "WWWWWWWWWWWWWW WWWWWWWWWWWWWWW"
    empty = stage.page(PAGE | {"good": "", "avoid": ""}, "2027-09-22")
    full = stage.page(PAGE | {"good": long, "avoid": long}, "2027-09-22")
    left, top, right, bottom = ImageChops.difference(empty.convert("RGB"), full.convert("RGB")).getbbox()
    assert len(long) == 30 and left >= 290 and top >= 90 and right <= tall.PAGE[0] - 30 and bottom <= 336   # what is really drawn, beside the labels
    assert {"GOOD FOR", "AVOID", long} <= {text for text, _ in blocks} and all(0 <= box[0] < box[2] <= 880 and 0 <= box[1] < box[3] <= 360 for _, box in blocks)


def test_the_header_is_the_page_heading(stage, blocks):
    for day in ("2027-01-02", None):
        blocks.clear()
        page = stage.page(PAGE, day)
        assert page.getpixel((20, 40))[:3] == tall.Short.HEADER and blocks[0][0] == tall.heading(day) and blocks[0][1][3] < 80


def test_the_closing_screen_with_a_calendar(stage, blocks):
    plain = closing(stage)
    blocks.clear()
    one = closing(stage, calendar=PAGE, day="2027-01-02")
    places = {text: box for text, box in blocks}
    assert places["Would you answer it?"][1] < tall.BAND[3] and places["The full show is on our channel, Test Night"][3] <= tall.CARD[1] and "Comment: yes or no" in places
    assert one.getpixel((120, 340)) == tall.Short.HEADER and not differs(plain, one, CAPTIONS)   # the page begins at 300
    assert differs(one, closing(stage, day="2027-01-03"), (100, 300, 980, 380)) and differs(one, closing(stage, calendar=PAGE | {"good": "Else"}), (100, 380, 980, 660))


def test_the_closing_screen_without_a_calendar_is_unchanged(stage, blocks, monkeypatch):
    def page(card, day):
        raise AssertionError("there is no calendar")
    monkeypatch.setattr(stage, "page", page, raising=False)
    closing(stage)
    places = {text: box for text, box in blocks}
    assert tall.CARD[0] < places["Would you answer it?"][1] and places["TEST NIGHT"][1] < tall.BAND[3] and places["The full show is on our channel, Test Night"][3] == tall.CARD[1] - 35
    stage.script = stage.script | {"calendar": PAGE}
    assert stage.frame(1).size == (1080, 1920)   # while he talks, nobody asks for it


def test_a_show_draws_its_own_page(stage, monkeypatch):
    asked = []
    monkeypatch.setattr(stage, "page", lambda card, day: asked.append((card, day)) or Image.new("RGBA", tall.PAGE, "red"), raising=False)
    frame = closing(stage, calendar=PAGE, day="2027-01-02")
    assert asked == [(PAGE, "2027-01-02")] and frame.getpixel((540, 302)) == frame.getpixel((540, 656)) == (255, 0, 0) != frame.getpixel((540, 298))
