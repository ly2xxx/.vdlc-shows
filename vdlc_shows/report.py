"""Warnings, and Markdown reports, printed and added to the run's summary on GitHub."""
from __future__ import annotations

import os
from pathlib import Path

STATUSES = ("ok", "warn", "skip", "fail")


def _cell(text: object) -> str:
    return " ".join(str(text).splitlines()).replace("|", "\\|")


def warning(title: str, text: object) -> None:
    """A warning on the run's page. GitHub reads it from one line of the log."""
    title = " ".join(title.split()).replace("%", "%25").replace(":", "%3A").replace(",", "%2C")
    print(f"::warning title={title}::" + " ".join(str(text).split()).replace("%", "%25"), flush=True)


class Report:
    def __init__(self, title: str):
        self.title = title
        self.rows: list[tuple[str, str, str]] = []

    def add(self, status: str, item: str, note: str = "") -> None:
        if status not in STATUSES:
            raise ValueError(f"{status!r} is not one of {', '.join(STATUSES)}")
        self.rows.append((status, item, note))

    @property
    def failed(self) -> bool:
        return any(status == "fail" for status, _, _ in self.rows)

    def markdown(self) -> str:
        lines = [f"## {_cell(self.title)}", "", "| Status | Item | Note |", "| :-- | :-- | :-- |"]
        lines += [f"| {' | '.join(map(_cell, row))} |" for row in self.rows]
        return "\n".join(lines) + "\n"

    def emit(self) -> None:
        text = self.markdown()
        print(text, end="")
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with Path(summary).open("a", encoding="utf-8") as file:
                file.write(text)
