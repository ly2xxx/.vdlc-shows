"""What is there and what is missing in a show's folder, for a person to read."""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import scripts, settings, short, timing
from .report import Report

# Each file, and what the engine uses from it: names in capitals are values, the others are called.
MODULES = {"sources": ("items", "facts", "arrange", "mark"), "prompts": ("INTRO", "topics", "script"), "checks": ("CARDS", "HOOK", "problems"),
           "stage": ("Show", "host_sheet", "Show.frame", "Show.stills")}


def _has(module: object, path: str) -> bool:
    for name in path.split("."):
        module = getattr(module, name, None)
    return module is not None if path.isupper() else callable(module)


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


def _episode(report: Report, show: settings.Show, folder: Path) -> None:
    """The script in an episode's folder, against the facts beside it: for one that a person changed."""
    try:
        script, facts = (json.loads((folder / name).read_text(encoding="utf-8")) for name in ("script.json", "facts.json"))
        language = script.get("lang") if isinstance(script, dict) else None
        problems, names = scripts.check(show, script, facts, language if language in show.languages else show.languages[0])
        if script.get("short") and short.wanted(show, script) and not problems:
            problems = [f"the Short's {wrong}" for clip in script["short"] if (wrong := short.problem(show, script, clip))]
    except (Exception, SystemExit) as error:
        report.add("fail", folder.name, f"can't be checked: {type(error).__name__}: {error}")
        return
    for problem in problems:
        report.add("fail", folder.name, problem)
    if not problems:
        report.add("ok", folder.name, f"about {timing.clock(timing.length(script))}; names to read: {', '.join(names) or 'none'}")


def run(folder: Path, episode: Path | None = None) -> Report:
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
            _module(report, show, name, (*needed, "Short.frame") if name == "stage" and show.short else needed)
        if episode:
            _episode(report, show, episode)
    if _is_set("OLLAMA_API_KEY"):
        report.add("ok", "Ollama key")
    else:
        report.add("warn", "Ollama key", "OLLAMA_API_KEY is not set: no script can be written")
    if _is_set("MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO"):
        report.add("ok", "mail settings")
    else:
        report.add("skip", "mail settings", "MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set: no emails")
    return report
