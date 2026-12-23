"""What a command says: to the terminal, and on GitHub also to the run's summary, to the steps that follow and as warnings."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

STATUSES = ("ok", "warn", "skip", "fail")


def _cell(text: object) -> str:
    return " ".join(str(text).splitlines()).replace("|", "\\|")


def warning(title: str, text: object) -> None:
    """A warning on the run's page. GitHub reads it from one line of the log."""
    title = " ".join(title.split()).replace("%", "%25").replace(":", "%3A").replace(",", "%2C")
    print(f"::warning title={title}::" + " ".join(str(text).split()).replace("%", "%25"), flush=True)


def _append(variable: str, text: str) -> None:
    if name := os.environ.get(variable):
        with Path(name).open("a", encoding="utf-8") as file:
            file.write(text)


def say(text: str) -> None:
    """Print Markdown, and add it to the run's summary."""
    print(text, flush=True)
    _append("GITHUB_STEP_SUMMARY", text + "\n")


def output(name: str, value: object) -> None:
    """A value for the workflow's later steps and jobs. It may have several lines."""
    end = f"end-{uuid.uuid4().hex}"   # no text can hold it by chance or on purpose
    _append("GITHUB_OUTPUT", f"{name}<<{end}\n{value}\n{end}\n")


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
        say(self.markdown().rstrip("\n"))
