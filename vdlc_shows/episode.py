"""What a run made, for a person to read: the pull request, the comment on the issue, the email and the run's page, all with the same table."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import quote

from . import short, timing
from .settings import LANGUAGES, Show

GITHUB = "https://github.com"
PAGE = "how-it-was-made.md"   # what `trace` writes beside the script


def _load(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"no readable {path.name} in {path.parent}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"no readable {path.name} in {path.parent}")
    return value


def said(text: object) -> str:
    """Text from the script, on one line, so that GitHub shows it as it is: no comment, tag, link, style or mention."""
    text = re.sub(r"([\\`*_\[\]#|~])", r"\\\1", " ".join(str(text).split()))
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("@", "@\u200b")


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _link(text: str, address: str) -> str:
    return f"[{text}]({address})" if address else text


def _address(file: Path, how: str = "blob") -> str:
    """Where GitHub shows a file of the episode, once REF, its branch or commit, is pushed."""
    repo, ref = _env("REPO"), _env("REF")
    return f"{GITHUB}/{repo}/{how}/{quote(ref)}/{quote(file.as_posix())}" if repo and ref else ""


class Made:
    """One language's episode: its script, its check, and the files beside them."""

    def __init__(self, show: Show, book: dict, links: dict):
        self.folder, self.label = Path(book["folder"]), LANGUAGES[book["language"]]
        self.script, self.check = _load(self.folder / "script.json"), _load(self.folder / "check.json")
        self.title = " ".join(str(self.script["title"]).split())[:100]
        timing.apply_timing(self.folder, self.script)
        self.show, self.seconds, self.name, self.links = show, timing.length(self.script), f"{show.prefix}-{self.folder.name}", links

    def _film(self, name: str, seconds: float) -> str:
        file = self.folder / name
        if not file.is_file():
            return "not made, see " + _link("the run", _env("RUN_URL"))
        return f"{_link('Download', self.links.get(name) or _env('RUN_URL'))}, {timing.clock(seconds)}, {file.stat().st_size / 1e6:.1f} MB"

    def video(self) -> str:
        return self._film(f"{self.name}.mp4", timing.LEAD + self.seconds + timing.WALK_OFF + timing.END_CARD)

    def short(self) -> str:
        """The Short and what is in it."""
        if not self.script.get("short") or not short.wanted(self.show, self.script):
            return "–"
        try:
            best = short.cut(self.show, self.script)
        except ValueError as error:
            return said(error)
        return f"{self._film(f'{self.name}-short.mp4', short.length(best))}: {' + '.join(said(segment['hook']) for segment in best['segments'])}"

    def book(self) -> str:
        files = [(text, self.folder / name) for text, name in (("PDF", f"{self.name}.pdf"), ("text", "script.md"))]
        return ", ".join(_link(text, _address(file)) for text, file in files if file.is_file()) or "not made, see " + _link("the run", _env("RUN_URL"))

    def cells(self) -> tuple[str, ...]:
        tries, names = self.check.get("tries", 1), self.check.get("names") or []
        return (self.video(), self.short(), self.book(), f"passed its checks on try {tries}, about {timing.clock(self.seconds)}", ", ".join(map(said, names)) or "nothing")

    def set(self) -> list[str]:
        """Every line of the set, folded away."""
        out = [f"<details><summary>The whole set in {self.label}</summary>", ""]
        for segment in self.script["segments"]:
            out += [f"**{said(segment['hook'])}**", ""]
            for line in segment["lines"]:
                how = f" *({said(line['direction'])})*" if line.get("direction") else ""
                beat = f" *[{said(line['beat'])}]*" if line.get("beat") else ""
                out += [f"> {said(line['text'])}{how}{beat}", ""]
        return [*out, "</details>", ""]


ROWS = ("Video", "Short", "Script book", "Script", "Read before posting")
MISSING = ("–", "–", "–", "did not pass its checks", "–")


def table(books: list[Made], failed: list[dict]) -> list[str]:
    """What was made: a column for each language, also for one without a script."""
    columns = [(book.label, book.cells()) for book in books] + [(LANGUAGES[item["language"]], MISSING) for item in failed]
    rows = [[f"**{row}**", *(cells[i] for _, cells in columns)] for i, row in enumerate(ROWS)]
    rows = [row for row in rows if row[0] != "**Short**" or set(row[1:]) != {"–"}]   # most shows make none
    lines = [["", *(label for label, _ in columns)], [":--"] * (len(columns) + 1)] + rows
    return [f"| {' | '.join(line)} |" for line in lines] + [""]


def report(show: Show, made: Path, out_dir: Path, links: dict | None = None, skipped: tuple[str, ...] = ()) -> str:
    """Write title.txt, pr.md (the pull request), report.md (the issue's comment and the email) and summary.md (the run's page) for what `write` made.
    `links` gives a video's address by its file name. Gives the title."""
    where = _load(Path(made))
    try:
        books, failed, marker = [Made(show, book, links or {}) for book in where["books"]], where.get("failed") or [], where.get("marker") or ""
        hidden = [marker, where["about"]] if where.get("about") else [marker]   # for the next runs
        if not books:
            raise ValueError(f"{made} has no episode: no script passed its checks")
        title = " / ".join(book.title for book in books)
        cover = _address(books[0].folder / "cover.jpg", "raw") if (books[0].folder / "cover.jpg").is_file() else ""
        what = ([f'<img src="{cover}" width="480" alt="The cover">', ""] if cover else []) + [text for book in books for text in (said(book.script["logline"]), "")] + table(books, failed)
        if (page := books[0].folder / PAGE).is_file():
            what += [f"{_link('How this episode was made', _address(page))}: every step, try, rule and question to the model, and the fact behind each line.", ""]
        for item in failed:
            what += [f"**No {LANGUAGES[item['language']]} version.** What the checks said of its last try:", "", *(f"- {said(problem)}" for problem in item["problems"][:12]), ""]
        sets = [line for book in books for line in book.set()]
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError(f"{made} or an episode in it is not in the report's shape: {type(error).__name__} {error}") from error

    issue, pull = _env("ISSUE"), _env("PR")
    stories = _link("the topics issue", f"{GITHUB}/{_env('REPO')}/issues/{issue}" if issue and _env("REPO") else "")
    then = [f"**Next:** review {_link('the pull request', pull)}. For another story, reply `/pick <number>` on {stories}.", ""]
    then += [f"**Skipped:** {' '.join(text.split())}", ""] if (text := " ".join(skipped)) else []
    again = " Either way its story is not suggested again." if marker else ""
    pages = {
        "title.txt": [title],
        "pr.md": [f"{show.name} episode for review, from {stories}.", "", f"### {said(title)}", "", *what,
                  "Code checked the numbers. Please check the names, the claims and whether it is funny.", "",
                  f"Merge to keep the scripts, the facts and the books in the repository. Close it to drop the episode.{again}", "", *hidden],
        "report.md": [f"### Episode ready: {said(title)}", "", *what, *then, *sets, *hidden],   # these here too: the pull request may not have opened
        "summary.md": [f"### {said(title)}", "", *what, *then],
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, lines in pages.items():
        (out_dir / name).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return title
