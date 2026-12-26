"""Pip's stage: a small picture, yellow while Pip speaks."""
from pathlib import Path

import reportlab
from PIL import Image, ImageDraw, ImageFont

from vdlc_shows import tall, timing

from . import look


class Show:
    mouth = None   # the engine gives one bool a frame, once the voice is recorded

    def __init__(self, script):
        self.script = script
        self.duration = timing.LEAD + timing.length(script) + timing.WALK_OFF + timing.END_CARD

    def frame(self, t):
        n = int(t * timing.FPS + 0.5)
        talking = bool(self.mouth) and n < len(self.mouth) and self.mouth[n]
        return Image.new("RGB", (64, 36), (250, 200, 40) if talking else (40, 40, 60))

    def stills(self):
        first = {row["index"]: row["start"] for row in reversed(timing.timeline(self.script))}
        return [self.frame(timing.LEAD + first[index]) for index in sorted(first)]


class Short(tall.Short):
    """Pip upright: a yellow square that opens while he speaks."""

    NAME = "Test Night"

    def font(self, size, bold=True):
        return ImageFont.truetype(str(Path(reportlab.__file__).parent / "fonts" / ("VeraBd.ttf" if bold else "Vera.ttf")), size)

    def room(self, t, beat, laughing):
        return Image.new("RGB", (1280, 720), (40, 40, 60) if not laughing else (90, 40, 60))

    def card(self, card):
        layer = Image.new("RGBA", (800, 400), look.PAPER)
        tall.Zoomed(layer, 2).text((20, 20), card["type"], font=self.font(40), fill="black")
        return layer

    def host(self, img, t, row, before, speaking, talking):
        ImageDraw.Draw(img).rectangle([440, 1000, 640, 1200], fill=(250, 200, 40) if talking else (90, 80, 40))


def host_sheet():
    return Image.new("RGB", (64, 20), look.PAPER)
