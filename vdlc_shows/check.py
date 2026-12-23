"""What is there and what is missing in a show's folder, for a person to read."""
from __future__ import annotations

import os
from pathlib import Path

from . import settings
from .report import Report

MODULES = {"sources": ("items", "facts"), "prompts": (), "checks": (), "stage": ("Show", "host_sheet", "Show.frame", "Show.stills")}   # each file, and what the engine calls


def _has(module: object, path: str) -> bool:
    for name in path.split("."):
        module = getattr(module, name, None)
    return callable(module)


def _is_set(*names: str) -> bool:
    return all(os.environ.get(name, "").strip() for name in names)


def _module(report: Report, show: settings.Show, name: str, needed: tuple[str, ...]) -> None:
    try:
        module = show.module(name)
    except settings.SettingsError as error:
        report.add("fail", f"{name}.py", str(error))
    except (Exception, SystemExit) as error:   # whatever the show's own file does
        report.add("fail", f"{name}.py", f"can't be imported: {type(error).__name__}: {error}")
    else:
        missing = [item for item in needed if not _has(module, item)]
        report.add("fail" if missing else "ok", f"{name}.py", f"has no {', '.join(missing)}" if missing else "")


def run(folder: Path) -> Report:
    try:
        show = settings.load(folder)
    except settings.SettingsError as error:
        report = Report(f"Check of {Path(folder).name}")
        for problem in error.problems:
            report.add("fail", "show.toml", problem)
    else:
        report = Report(f"Check of {show.name}")
        report.add("ok", "show.toml", f"{show.host}, {' and '.join(show.languages)}, {show.seconds[0]} to {show.seconds[1]} seconds")
        for name, needed in MODULES.items():
            _module(report, show, name, needed)
    if _is_set("OLLAMA_API_KEY"):
        report.add("ok", "Ollama key")
    else:
        report.add("warn", "Ollama key", "OLLAMA_API_KEY is not set: no script can be written")
    if _is_set("MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO"):
        report.add("ok", "mail settings")
    else:
        report.add("skip", "mail settings", "MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set: no emails")
    return report
