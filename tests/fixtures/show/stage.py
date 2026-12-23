"""Pip's stage: a small picture, yellow while Pip speaks."""
from PIL import Image

from vdlc_shows import timing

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


def host_sheet():
    return Image.new("RGB", (64, 20), look.PAPER)
