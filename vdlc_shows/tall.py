"""The upright picture of a Short, for a phone: the headline on top, the card, the host large in the middle, and his words under him.

A show's stage.py makes its own look with a class `Short` of this one. It says which colours and letters it uses, and draws three things:
the room, a card, and the host. All the rest, with the times, is here. YouTube puts its own buttons over the lowest fifth and the right edge.
"""
from __future__ import annotations

import datetime as dt
import random

from PIL import Image, ImageDraw

from . import timing, words
from .short import EDGES, LAUGHS

W, H = 1080, 1920
BAND = (60, 110, 1020, 280)      # the headline
CARD = (300, 760)                # the card, from its top to its bottom
CAPTIONS = (1440, 1630)
PAGE = (880, 360)                # the calendar's page, on the closing screen from the card's top
GOOD, AVOID, PAPER = (38, 128, 84), (190, 44, 44), (253, 249, 238)
HOOK_SECONDS = 2.2               # a later clip opens with its hook, where the headline is
CAPTION_SIZE, CAPTION_WIDTH = 64, 860
STOPS = ".!?;:…"


class Zoomed:
    """An ImageDraw that draws everything larger, letters too, so that a card made for the wide picture stays sharp here."""

    def __init__(self, img: Image.Image, zoom: float):
        self.draw, self.zoom = ImageDraw.Draw(img), zoom

    def _scaled(self, value):
        return [self._scaled(one) for one in value] if isinstance(value, list) else tuple(self._scaled(one) for one in value) if isinstance(value, tuple) else value * self.zoom

    def textlength(self, *what, **more):   # in the card's own measure
        return self.draw.textlength(*what, **more)

    def textbbox(self, *what, **more):
        return self.draw.textbbox(*what, **more)

    def text(self, at, text, font, **more) -> None:
        self.draw.text(self._scaled(tuple(at)), text, font=font.font_variant(size=round(font.size * self.zoom)), **more)

    def __getattr__(self, shape: str):
        def draw(where, *radius, **more):
            more |= {"radius": radius[0]} if radius else {}
            getattr(self.draw, shape)(self._scaled(where), **{key: round(value * self.zoom) if key in ("width", "radius") else value for key, value in more.items()})
        return draw


def heading(day: str | None) -> str:
    """What stands on top of the calendar's page: "SATURDAY 2 JANUARY"."""
    if not day:
        return "TODAY'S CALENDAR"
    date = dt.date.fromisoformat(day)
    return f"{date:%A} {date.day} {date:%B}".upper()


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _lines(measure, pieces: list[str], room: float) -> list[tuple[int, int]]:
    """The words in lines, each as (first word, last word + 1): a sentence ends its line, and no line has one short word alone."""
    lines, start = [], 0
    for i in range(1, len(pieces) + 1):
        if i == len(pieces) or pieces[i - 1][-1] in STOPS or measure(" ".join(pieces[start:i + 1])) > room:
            lines.append((start, i))
            start = i
    for n in range(1, len(lines)):
        (first, last), (_, end) = lines[n - 1], lines[n]
        if end - last == 1 and last - first > 2 and pieces[last - 1][-1] not in STOPS:
            lines[n - 1], lines[n] = (first, last - 1), (last - 1, end)
    return lines


def _pages(measure, pieces: list[str], room: float) -> list[list[tuple[int, int]]]:
    """The caption's pages: two lines at most, and a new one after a sentence."""
    pages, page = [], []
    for line in _lines(measure, pieces, room):
        page.append(line)
        if len(page) == 2 or pieces[line[1] - 1][-1] in STOPS:
            pages.append(page)
            page = []
    return pages + ([page] if page else [])


def _word_times(row: dict) -> list[float]:
    """When each word begins: longer words take longer, inside each recorded part of the line."""
    out = []
    for part in row["line"].get("parts") or [{"words": len(row["words"]), "start": 0.0, "end": row["speech"]}]:
        chunk = row["words"][len(out):len(out) + part["words"]]
        total, before = sum(len(word) + 2 for word in chunk), 0
        for word in chunk:
            out.append(row["start"] + part["start"] + (part["end"] - part["start"]) * before / total)
            before += len(word) + 2
    return out + [row["start"] + row["speech"]] * (len(row["words"]) - len(out))


class Short:
    """The set of `short.cut` as a picture at t seconds. `mouth`, one bool a frame, opens his mouth with the recorded voice."""

    NAME = ""                                  # the show's
    INK, CREAM, LIGHT, SCREEN = (24, 22, 30), (250, 244, 228), (255, 214, 64), (20, 26, 58)   # lines, letters, what stands out, the closing question's ground
    HEADER = (190, 44, 44)                     # the band on top of the calendar's page
    ROOM = (375, 0, 780, 720)                  # what is seen of the wide room: as wide to its height as this picture
    LAUGHS = LAUGHS                            # the beats that show the audience laughing

    def font(self, size: int, bold: bool = True):
        raise NotImplementedError

    def room(self, t: float, beat: str, laughing: float) -> Image.Image:
        """The room behind him, as in the wide picture, without the host. `laughing` is how much the audience moves, 0 when nobody laughs."""
        raise NotImplementedError

    def card(self, card: dict) -> Image.Image:
        """A segment's card with a clear ground, large enough to stay sharp when it is CARD high."""
        raise NotImplementedError

    def host(self, img: Image.Image, t: float, row: dict, before: dict | None, speaking: bool, talking: bool) -> None:
        """Draw him in the middle, large. `row` and `before` are his line and the one before it; `talking` says whether his mouth is open now."""
        raise NotImplementedError

    def page(self, card: dict, day: str | None) -> Image.Image:
        """The calendar's page for the closing screen, PAGE large with a clear ground. A show may draw its own."""
        img, (wide, high) = Image.new("RGBA", PAGE, (*self.INK, 0)), PAGE
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, wide - 1, high - 1], 14, fill=PAPER, outline=self.INK, width=7)
        d.rounded_rectangle([0, 0, wide - 1, 76], 14, fill=self.HEADER, outline=self.INK, width=7)
        self.block(d, heading(day), (20, 8, wide - 20, 70), 48, (255, 255, 255))
        self.advice(d, card, (26, 94, wide - 30, 334))
        return img

    def advice(self, d: ImageDraw.ImageDraw, card: dict, box: tuple[int, int, int, int]) -> None:
        """What the day is good for and what to avoid, one under the other in this part of the page."""
        left, top, right, bottom = box
        high = (bottom - top - 16) // 2
        for y, name, colour, text in ((top, "GOOD FOR", GOOD, card["good"]), (bottom - high, "AVOID", AVOID, card["avoid"])):
            d.rounded_rectangle([left, y, left + 244, y + high], 10, fill=colour, outline=self.INK, width=4)
            self.block(d, name, (left + 12, y + 6, left + 232, y + high - 6), 46, (255, 255, 255))
            self.block(d, text, (left + 264, y, right, y + high), 54, self.INK)

    def headline(self, d: ImageDraw.ImageDraw) -> None:
        """What the story is, on top nearly all the time: a clip can come from the middle of the set."""
        self.band(d, self.script["title"])

    def __init__(self, script: dict):
        self.script, self.mouth, self.rows = script, None, timing.timeline(script)
        measure = ImageDraw.Draw(Image.new("L", (1, 1))).textlength
        for row in self.rows:
            row |= {"start": row["start"] + EDGES[0], "speech": timing.speech_seconds(row["line"]), "beat": row["line"].get("beat") or "", "words": row["line"]["text"].split()}
            row |= {"times": _word_times(row), "pages": _pages(lambda text: measure(text, font=self.font(CAPTION_SIZE)), row["words"], CAPTION_WIDTH)}
        self.end = self.rows[-1]["start"] + self.rows[-1]["seconds"]
        self.duration = self.end + EDGES[1] + EDGES[2]
        self.starts = [next(row["start"] for row in self.rows if row["index"] == index) for index in range(len(script["segments"]))]
        self.cards = []
        for segment in script["segments"]:
            card, high = self.card(segment["card"]), CARD[1] - CARD[0]
            self.cards.append(card.resize((round(card.width * high / card.height), high), Image.Resampling.LANCZOS))

    def frame(self, t: float) -> Image.Image:
        begun = [row for row in self.rows if row["start"] <= t + 0.01] or self.rows[:1]
        row, before, over = begun[-1], begun[-2] if len(begun) > 1 else None, t > self.end
        speaking, said = row["start"] <= t < row["start"] + row["speech"], row["start"] + row["speech"]
        beat = "applause" if over else row["beat"].casefold() if t >= said else ""
        since, laughs = t - (self.end if over else said), any(word in beat for word in self.LAUGHS)
        img = self.room(t, beat, (1.6 if over or "big" in beat else 1.0) * min(1.0, since / 0.15) if laughs else 0.0).crop(self.ROOM).resize((W, H), Image.Resampling.BICUBIC)
        img = Image.blend(img, Image.new("RGB", (W, H), self.INK), 0.3)
        d, index = ImageDraw.Draw(img), row["index"]
        calendar = self.script.get("calendar")
        if over and calendar:
            self._calendar(img, d, calendar)
        elif over:
            self._question(d)
        else:
            card, away = self.cards[index], 1 - ease((t - self.starts[index]) / 0.35) if index else 0.0
            img.paste(card, ((W - card.width) // 2 + int(W * away), CARD[0]), card)
        n = int(t * timing.FPS)
        talking = speaking and (int(t * 8) % 2 == 0 if self.mouth is None else n < len(self.mouth) and bool(self.mouth[n]))
        if over:   # he waits for the answer with a smile
            row, before = row | {"line": row["line"] | {"mood": "happy"}, "start": self.end}, row
        self.host(img, t, row, before, speaking, talking)
        if over:
            self.band(d, self.script["end_card"][0] if calendar else self.NAME.upper())
        elif index and t - self.starts[index] < HOOK_SECONDS:
            self.band(d, self.script["segments"][index]["hook"])
        else:
            self.headline(d)
        if laughs:
            self._laugh(d, since, int(row["start"] * 10))
        self._caption(img, t, row, over)
        return img

    # ------------------------------------------------------------ the pieces

    def block(self, d: ImageDraw.ImageDraw, text: str, box: tuple[float, float, float, float], start: int, fill, bold: bool = True) -> None:
        """The text as large as the box allows, in the middle of it."""
        left, top, right, bottom = box
        for size in range(start, 23, -2):
            face, step = self.font(size, bold), size * 1.2
            lines, line = [], ""
            for word in text.split():
                longer = f"{line} {word}".strip()
                if line and d.textlength(longer, font=face) > right - left:
                    lines.append(line)
                    longer = word
                line = longer
            lines.append(line)
            if len(lines) * step <= bottom - top and max(d.textlength(line, font=face) for line in lines) <= right - left:
                break
        for i, line in enumerate(lines):
            d.text(((left + right) / 2, (top + bottom) / 2 + step * (i - (len(lines) - 1) / 2)), line, font=face, fill=fill, anchor="mm")

    def band(self, d: ImageDraw.ImageDraw, text: str) -> None:
        left, top, right, bottom = BAND
        d.rounded_rectangle(BAND, 26, fill=self.LIGHT, outline=self.INK, width=8)
        self.block(d, text, (left + 34, top + 14, right - 34, bottom - 14), 84, self.INK)

    def _question(self, d: ImageDraw.ImageDraw) -> None:
        """Where the card was: the script's question, and where the rest of the set is."""
        (top, bottom), left, right = CARD, 90, W - 90
        d.rounded_rectangle([left, top, right, bottom], 26, fill=self.SCREEN, outline=self.LIGHT, width=8)
        self.block(d, self.script["end_card"][0], (left + 40, top + 24, right - 40, bottom - 160), 84, self.CREAM)
        self._channel(d, (left + 40, bottom - 145, right - 40, bottom - 30))

    def _calendar(self, img: Image.Image, d: ImageDraw.ImageDraw, card: dict) -> None:
        """Where the card was: the calendar's page, and where the full show is. The question is on top."""
        page, left = self.page(card, self.script.get("day")), (W - PAGE[0]) // 2
        img.paste(page, (left, CARD[0]), page)
        self._channel(d, (left, CARD[0] + PAGE[1] + 14, W - left, CARD[1]))

    def _channel(self, d: ImageDraw.ImageDraw, box: tuple[int, int, int, int]) -> None:
        left, top, right, bottom = box
        d.rounded_rectangle(box, 18, fill=self.LIGHT)
        self.block(d, f"The full show is on our channel, {self.NAME}", (left + 20, top + 5, right - 20, bottom - 5), 46, self.INK)

    def _laugh(self, d: ImageDraw.ImageDraw, since: float, seed: int) -> None:
        """"HA" going up on both sides of him, one after another, so that none covers another."""
        pick = random.Random(seed)
        for i in range(6):
            age, x = since - i * 0.16 - pick.uniform(0, 0.05), pick.randint(*((890, 975) if i % 2 else (100, 190)))
            if 0 < age < 1.1:
                d.text((x, 1360 - age * 400), "HA!" if i % 3 else "HA", font=self.font(70), fill=self.LIGHT, stroke_width=7, stroke_fill=self.INK, anchor="mm")

    def _caption(self, img: Image.Image, t: float, row: dict, over: bool) -> None:
        """The words he says, coloured once he has said them; then the room's reaction, once he has stopped."""
        top, bottom = CAPTIONS
        ground = img.crop((0, top, W, bottom))
        img.paste(Image.blend(ground, Image.new("RGB", ground.size, (0, 0, 0)), 0.66), (0, top))
        d, face, middle = ImageDraw.Draw(img), self.font(CAPTION_SIZE), (top + bottom) / 2
        if over:
            return self.block(d, (self.script["end_card"][1:] or ["Tell us in the comments"])[0], (110, top, W - 110, bottom), CAPTION_SIZE, self.CREAM)
        if t >= row["start"] + row["speech"] + 0.1:
            if row["beat"]:
                d.text((W / 2, middle), f"( {words.reaction(row['beat'], 'en')} )", font=self.font(48, False), fill=(215, 215, 225), anchor="mm")
            return None
        said = sum(at <= t for at in row["times"])
        page = next((page for page in row["pages"] if page[-1][1] >= max(said, 1)), row["pages"][-1])
        for n, (first, last) in enumerate(page):
            x = W / 2 - d.textlength(" ".join(row["words"][first:last]), font=face) / 2
            for i in range(first, last):
                d.text((x, middle + 80 * (n - (len(page) - 1) / 2)), row["words"][i], font=face, fill=self.LIGHT if i < said else self.CREAM, anchor="lm")
                x += d.textlength(row["words"][i] + " ", font=face)
        return None
