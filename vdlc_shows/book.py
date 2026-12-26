"""An episode's script book, for whoever films it: script.md, a PDF with pictures of the show, and its cover."""
from __future__ import annotations

import bisect
import functools
import io
import json
import unicodedata
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from . import settings, timing, words

TRUETYPE = "/usr/share/fonts/truetype/"
FONTS = {"en": (f"{TRUETYPE}dejavu/DejaVuSans.ttf", f"{TRUETYPE}dejavu/DejaVuSans-Bold.ttf"), "zh": (f"{TRUETYPE}wqy/wqy-zenhei.ttc",) * 2}   # plain and bold
PACKAGES = {"en": "fonts-dejavu-core", "zh": "fonts-wqy-zenhei"}
GREY, LIGHT, BLUE, BROWN = (0.3, 0.3, 0.3), (0.45, 0.45, 0.45), (0.18, 0.36, 0.66), (0.6, 0.3, 0.0)
COLUMNS = (("en", 0.0, 0.34), ("zh", 0.36, 0.30), ("why", 0.68, 0.32))   # of the adaptation notes: where each starts, and its share of the width


class Book:
    """One episode's texts and times, ready for both files."""

    def __init__(self, show: settings.Show, episode: str, script: dict, facts: dict, voice: str | None):
        self.show, self.script, self.facts = show, script, facts
        self.language = script.get("lang") if script.get("lang") in show.languages else show.languages[0]
        own = show.book.get(self.language, {})
        self.words = words.WORDS[self.language] | own.get("words", {})
        self.rows = timing.timeline(script)
        self.values = {"show": self.words["show"] or show.name, "host": self.words["host"] or show.host, "episode": episode, "title": script["title"],
                       "time": timing.clock(timing.length(script)), "segments": len(script["segments"]), "voice": voice or ""}
        self.values |= {key: facts.get(key) or "" for key in ("fetched", "source", "rule")}
        self.values["times"] = self.say("estimated" if voice is None else "recorded")
        self.intro = [words.fill(text, self.values) for text in own.get("intro", [])]
        self.notes = [(label, words.fill(text, self.values)) for label, text in own.get("notes", {}).items()]

    def say(self, word: str, **more: object) -> str:
        return words.fill(self.words[word], self.values | more)

    def mine(self, index: int) -> list[dict]:
        return [row for row in self.rows if row["index"] == index]

    def span(self, rows: list[dict]) -> str:
        return self.say("span", start=timing.clock(rows[0]["start"]), end=timing.clock(rows[-1]["start"] + rows[-1]["seconds"]))

    def card(self, card: dict) -> str:
        """The card in words: the show's own, or its texts one after the other."""
        describe = getattr(self.show.module("checks"), "describe", None)
        return describe(card, self.language) if describe else ". ".join(_joined(value) for key, value in card.items() if key != "type")

    def beat(self, line: dict) -> str:
        return self.say("beat", beat=words.reaction(line["beat"], self.language))

    def sources(self) -> list[tuple[str, str, list[str]]]:
        """(name, address, lines) of every part of the fact sheet."""
        links = [source.get("url", "") for source in self.facts.get("sources", [])]
        return [(section.get("title", ""), links[i] if i < len(links) else "", section.get("lines", [])) for i, section in enumerate(self.facts["sections"])]


def _joined(value: object) -> str:
    if isinstance(value, dict):
        return ": ".join(map(_joined, value.values()))
    return "; ".join(map(_joined, value)) if isinstance(value, list) else str(value)


# ---------------------------------------------------------------- script.md

def markdown(book: Book) -> str:
    say, script = book.say, book.script
    out = [f"# {book.values['show']}: {script['title']}", script["logline"], say("about"), *book.intro, f"## {say('host_title')}"]
    out += [f"**{label}.** {text}" for label, text in book.notes]
    if script.get("adaptation"):
        rows = [[note[key].replace("|", "\\|") for key, _, _ in COLUMNS] for note in script["adaptation"]]
        head = [[say(f"column_{key}") for key, _, _ in COLUMNS], [":--"] * len(COLUMNS)]
        out += [f"## {say('adaptation')}", say("adaptation_intro"), "\n".join(f"| {' | '.join(' '.join(cell.split()) for cell in row)} |" for row in head + rows)]
    for index, segment in enumerate(script["segments"]):
        rows = book.mine(index)
        out += [f"## {index + 1}. {segment['name']} ({book.span(rows)})", f"**{say('hook').strip()}** {segment['hook']}", f"*{say('card')}{book.card(segment['card'])}*"]
        for row in rows:
            line = row["line"]
            out += [f"*({line['direction']})*"] if line.get("direction") else []
            out += [f"**{book.values['host']}** ({say(line['mood'])}, {timing.clock(row['start'])}): {line['text']}"]
            out += [f"*{book.beat(line)}*"] if line.get("beat") else []
    out += [f"**{say('end_card').strip()}** {' / '.join(script['end_card'])}", f"## {say('facts')}", say("read") if book.values["fetched"] else "", say("facts_intro")]
    for name, address, lines in book.sources():
        out += [f"**{name}**", f"<{address}>" if address else "", *(f"- {line}" for line in lines)]
    return "\n\n".join(part for part in out if part) + "\n"


# ---------------------------------------------------------------- the PDF

@functools.lru_cache(maxsize=4)
def _letters(files: tuple[str, str]) -> frozenset[int]:
    """The characters both fonts can draw, without their few crude emoji and the marks that ask for one."""
    both = set.intersection(*(set(TTFont("letters", file).face.charToGlyph) for file in files))
    return frozenset(code for code in both if code < 0x1F000 and not 0xFE00 <= code <= 0xFE0F)


def drawable(text: str, files: tuple[str, str]) -> str:
    """The text in letters the fonts have, so that none shows as a box: "Šeško" may become "Sesko"."""
    kept = []
    for letter in text:
        if letter.isspace():
            kept.append(" ")
        elif ord(letter) in _letters(files) and unicodedata.category(letter)[0] != "C":
            kept.append(letter)
        else:   # an accented, full-width or styled letter has a plain form; an emoji has none
            kept += ["·"] if letter == "•" else [part for part in unicodedata.normalize("NFKD", letter) if part.isascii() and part.isprintable()]
    return " ".join("".join(kept).split())


def wrap(measure, text: str, width: float) -> list[str]:
    """The text in lines of at most this width: between words, or between Chinese characters. A piece that is wider than a line is broken."""
    glue = "" if timing.CJK.search(text) else " "
    lines, current = [], ""
    for piece in timing.tokens(text):
        joined = f"{current}{glue}{piece}" if current else piece.lstrip()
        if current and measure(joined) > width:
            lines.append(current)
            joined = piece.lstrip()
        while measure(joined) > width and len(joined) > 1:
            cut = max(1, bisect.bisect_right(range(1, len(joined)), width, key=lambda n: measure(joined[:n])))   # the most letters that fit
            lines.append(joined[:cut])
            joined = joined[cut:]
        current = joined
    return lines + ([current] if current else [])


class Pdf:
    """A4 pages written from the top down. `y` is where the next thing goes; a full page is followed by a new one."""

    def __init__(self, files: tuple[str, str], footer: str, more: str):
        for name, file in zip(("Book", "Book-Bold"), files):
            pdfmetrics.registerFont(TTFont(name, file))
        self.files, self.file = files, io.BytesIO()
        self.canvas = canvas.Canvas(self.file, pagesize=A4)
        self.canvas.setTitle(footer)
        self.footer, self.more, self.heading, self.pages = footer, more, None, 0
        self.margin = self.low = 18 * mm
        self.width, self.top = A4[0] - 2 * self.margin, A4[1] - 22 * mm
        self.y = self.top

    def lines(self, text: str, size: float, bold: bool, width: float) -> list[str]:
        return wrap(lambda part: pdfmetrics.stringWidth(part, "Book-Bold" if bold else "Book", size), drawable(text, self.files), width)

    def height(self, text: str, size: float = 10, bold: bool = False, indent: float = 0) -> float:
        return len(self.lines(text, size, bold, self.width - indent)) * size * 1.38

    def draw(self, text: str, x: float, y: float, size: float, bold: bool = False, colour=(0, 0, 0), right: bool = False) -> None:
        self.canvas.setFont("Book-Bold" if bold else "Book", size)
        self.canvas.setFillColorRGB(*colour)
        (self.canvas.drawRightString if right else self.canvas.drawString)(x, y, drawable(text, self.files))

    def text(self, text: str, size: float = 10, bold: bool = False, colour=(0, 0, 0), indent: float = 0, gap: float = 0) -> None:
        """Wrapped text, after a gap. It goes on to a new page when this one is full."""
        self.y -= gap if text else 0
        for line in self.lines(text, size, bold, self.width - indent):
            if self.y - size * 1.38 < self.low:
                self.page()
            self.y -= size * 1.38
            self.draw(line, self.margin + indent, self.y + size * 0.3, size, bold, colour)

    def picture(self, image: Image.Image, gap: float) -> None:
        height = self.width * image.height / image.width
        if self.y - gap - height < self.low:
            self.page()
        self.y -= gap + height
        self.canvas.drawImage(ImageReader(io.BytesIO(jpeg(image))), self.margin, self.y, self.width, height)

    def row(self, cells: list[tuple[str, float, float, bool]], size: float = 9, colour=(0, 0, 0)) -> None:
        """Texts side by side, each (text, x, width, bold), with a line under them. A row stays together when a page can hold it."""
        columns = [(self.lines(text, size, bold, width), x, bold) for text, x, width, bold in cells]
        tall, step = max(len(lines) for lines, _, _ in columns), size * 1.38
        if self.y - tall * step - 3 * mm < self.low and tall * step < (self.top - self.low) * 0.8:
            self.page()
        for i in range(tall):
            if self.y - step < self.low:
                self.page()
            self.y -= step
            for lines, x, bold in columns:
                if i < len(lines):
                    self.draw(lines[i], self.margin + x, self.y + size * 0.3, size, bold, colour)
        self.canvas.setStrokeColorRGB(0.85, 0.85, 0.85)
        self.canvas.line(self.margin, self.y - 1 * mm, self.margin + self.width, self.y - 1 * mm)
        self.y -= 3 * mm

    def title(self, text: str, right: str = "") -> None:
        """A page's heading, repeated when its text goes on to another page."""
        self.heading = (text, right)
        self.draw(right, self.margin + self.width, self.y, 10, colour=LIGHT, right=True)
        room = self.width - pdfmetrics.stringWidth(right, "Book", 10) - 6 * mm
        size = 17
        while size > 9 and pdfmetrics.stringWidth(text, "Book-Bold", size) > room:
            size -= 0.5
        for line in self.lines(text, size, True, room):
            self.draw(line, self.margin, self.y, size, True)
            self.y -= size * 1.3
        self.y += size * 0.5

    def end(self) -> None:
        self.pages += 1
        self.draw(self.footer, self.margin, 10 * mm, 8, colour=LIGHT)
        self.draw(str(self.pages), self.margin + self.width, 10 * mm, 8, colour=LIGHT, right=True)
        self.canvas.showPage()
        self.y = self.top

    def page(self) -> None:
        """Go on at the top of a new page, under the same heading."""
        self.end()
        if self.heading:
            text, right = self.heading
            self.title(text if text.endswith(self.more) else text + self.more, right)


def jpeg(image: Image.Image) -> bytes:
    out = io.BytesIO()
    image.convert("RGB").save(out, "JPEG", quality=88)
    return out.getvalue()


def cover(drawn: object, stills: list[Image.Image] | None = None) -> Image.Image:
    """The picture that stands for the episode in a list: the stage's own `cover()`, or its first scene."""
    return drawn.cover() if hasattr(drawn, "cover") else (stills or drawn.stills())[0]


def _line(pdf: Pdf, book: Book, row: dict) -> None:
    """One line of the set, kept together: what the host acts out, the mood, the words and the sound."""
    line, indent = row["line"], 16 * mm
    direction = f"({line['direction']})" if line.get("direction") else ""
    beat = book.beat(line) if line.get("beat") else ""
    speaker = book.say("speaker", mood=book.say(line["mood"]))
    parts = ((direction, 9.5, False, GREY), (speaker, 9, False, LIGHT), (line["text"], 11, True, (0, 0, 0)), (beat, 9.5, False, GREY))
    if pdf.y - 5 * mm - sum(pdf.height(text, size, bold, indent) for text, size, bold, _ in parts) < pdf.low:
        pdf.page()
    pdf.y -= 3 * mm
    for text, size, bold, colour in parts:
        if text is speaker:
            pdf.draw(timing.clock(row["start"]), pdf.margin, pdf.y - 9 * 1.08, 9, colour=LIGHT)
        pdf.text(text, size, bold, colour, indent)


def pdf(book: Book, pictures: list[Image.Image], sheet: Image.Image, files: tuple[str, str]) -> tuple[bytes, int]:
    """(the PDF, its number of pages): the title, the host, the notes of an adapted set, a page for each segment with its picture, and the facts."""
    say, script = book.say, book.script
    out = Pdf(files, say("footer"), say("more"))
    out.text(book.values["show"], 32, True, gap=8 * mm)
    out.text(script["title"], 19, True, gap=3 * mm)
    out.text(script["logline"], 12, gap=3 * mm)
    out.picture(pictures[0], 6 * mm)
    out.text(say("about"), gap=6 * mm)
    for text in book.intro:
        out.text(text, gap=2 * mm)
    out.end()

    out.title(say("host_title"))
    out.picture(sheet, 2 * mm)
    for label, text in book.notes:
        out.text(label, 11, True, gap=4 * mm)
        out.text(text, gap=1 * mm)
    out.end()

    if script.get("adaptation"):
        out.title(say("adaptation"))
        out.text(say("adaptation_intro"), 9.5, colour=GREY, gap=2 * mm)
        out.y -= 3 * mm
        out.row([(say(f"column_{key}"), x * out.width, share * out.width, True) for key, x, share in COLUMNS], 10)
        for note in script["adaptation"]:
            out.row([(note[key], x * out.width, share * out.width, key == "zh") for key, x, share in COLUMNS], colour=GREY)
        out.end()

    for index, (segment, picture) in enumerate(zip(script["segments"], pictures, strict=True)):
        rows = book.mine(index)
        out.title(f"{index + 1}. {segment['name']}", book.span(rows))
        out.picture(picture, 2 * mm)
        out.text(say("hook") + segment["hook"], 11, True, BROWN, gap=3 * mm)
        out.text(say("card") + book.card(segment["card"]), 9.5, colour=BLUE, gap=1 * mm)
        for row in rows:
            _line(out, book, row)
        if index == len(pictures) - 1:
            out.text(say("end_card") + " / ".join(script["end_card"]), 9.5, colour=BLUE, gap=4 * mm)
        out.end()

    out.title(say("facts"))
    out.text(say("read") if book.values["fetched"] else "", 9, colour=GREY, gap=2 * mm)
    out.text(say("facts_intro"), 9, colour=GREY, gap=1 * mm)
    for name, address, lines in book.sources():
        if out.y < out.low + 30 * mm:   # a source's name stays with its first lines
            out.page()
        out.text(name, 11, True, gap=5 * mm)
        out.text(address, 8.5, colour=BLUE, gap=1 * mm)
        for line in lines:
            out.text(line, 9.5, gap=1.5 * mm)
    out.end()
    out.canvas.save()
    return out.file.getvalue(), out.pages


# ---------------------------------------------------------------- the files

def _read(folder: Path, name: str, key: str) -> dict:
    try:
        value = json.loads((folder / name).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"no readable {name} in {folder}: {error}") from error
    if not isinstance(value, dict) or not isinstance(value.get(key), list):
        raise ValueError(f"no readable {name} in {folder}: it needs {key}")
    return value


def make(show: settings.Show, folder: Path) -> tuple[Path, int]:
    """Write script.md, <prefix>-<episode>.pdf and cover.jpg beside the episode's script, with the recorded times when it has them. Gives the PDF's path
    and its number of pages. All of it is made before a file is written, so an episode that can't have a book keeps its last one."""
    folder = Path(folder).resolve()
    script, facts = _read(folder, "script.json", "segments"), _read(folder, "facts.json", "sections")
    if not script["segments"]:
        raise ValueError(f"script.json in {folder} has no segments")
    try:
        voice = str(json.loads((folder / "timing.json").read_text(encoding="utf-8")).get("voice") or "") if timing.apply_timing(folder, script) else None
        book = Book(show, folder.name, script, facts, voice)
        text = markdown(book)   # it reads every field the PDF needs
    except (AttributeError, IndexError, KeyError, TypeError, json.JSONDecodeError) as error:
        raise ValueError(f"script.json, facts.json or timing.json in {folder} is not in the book's shape: {type(error).__name__} {error}") from error
    files = FONTS[book.language]
    if missing := [file for file in files if not Path(file).is_file()]:
        raise OSError(f"the font {missing[0]} is missing: install {PACKAGES[book.language]}")
    stage = show.module("stage")
    drawn = stage.Show(script)
    pictures = drawn.stills()
    if len(pictures) != len(script["segments"]):
        raise ValueError(f"the stage gave {len(pictures)} stills for {len(script['segments'])} segments")
    front = jpeg(cover(drawn, pictures))
    content, pages = pdf(book, pictures, stage.host_sheet(), files)
    out = folder / f"{show.prefix}-{folder.name}.pdf"
    (folder / "script.md").write_text(text, encoding="utf-8")
    (folder / "cover.jpg").write_bytes(front)
    out.write_bytes(content)
    return out, pages
