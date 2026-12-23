"""Pip's stage."""
from . import look


class Show:
    def __init__(self, script):
        self.script = script

    @property
    def duration(self):
        return 0

    def frame(self, t):
        return None

    def stills(self):
        return []


def host_sheet():
    return look.MARKER
