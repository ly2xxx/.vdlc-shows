<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-4@2197ef4 -->
## Summary
Adds a printable, source-backed A4 script book and a consistent episode report to the engine. Shows can define book wording per language in `book.py`/`words.py`; `book` and `report` become CLI commands, with fixture and README updates.

## Behaviour
1. Given a `show.toml` with `[book.en]` and no `[book.zh]`, when `settings.load` succeeds, then `show.book` contains `en` and no `zh`, and the omitted language is not reported as a problem.
2. Given a `show.toml` without `[book]`, when `settings.load` succeeds, then `show.book` is `{}`.
3. Given `[book.en]` with only `intro`, `notes` and `words`, when `settings.load` succeeds, then no book problem is reported.
4. Given `[book.<language>]` for a language other than `en` or `zh`, when `settings.load` runs, then `SettingsError.problems` names that key.
5. Given a `[book.<language>]` table with a key other than `intro`, `notes` or `words`, when `settings.load` runs, then `SettingsError.problems` names that key.
6. Given a `[book.<language>]` table whose `intro`, `notes` or `words` value is not the shape the design gives, when `settings.load` runs, then `SettingsError.problems` names the bad key.
7. Given empty text, when `words.fill(text, values)` is called, then it returns an empty string and `words.places(text)` returns an empty list.
8. Given text with a known `{place}`, when `words.fill(text, values)` is called, then only the known place is replaced with its value.
9. Given text with an unknown `{place}`, when `words.fill(text, values)` is called, then that place is left unchanged and `words.places(text)` lists it.
10. Given text with braces that are not known places, when `words.fill(text, values)` is called, then it does not use `str.format` and does not raise for those braces.
11. Given a reaction request, when `words.reaction(says, language)` is called, then it returns the Chinese sound wording from `WORDS`.
12. Given a valid episode folder, when `book.make(show, folder)` completes, then it writes `script.md`, `<prefix>-<episode>.pdf` and `cover.jpg` in the episode folder and returns the PDF and its page count.
13. Given a valid episode folder, when `book.make(show, folder)` writes `cover.jpg`, then the image is the first still saved at quality 88.
14. Given any failure before `book.make(show, folder)` completes, when it raises, then none of `script.md`, `<prefix>-<episode>.pdf` or `cover.jpg` is written.
15. Given a generated script book, when the PDF is inspected, then it has an A4 title page.
16. Given the stage module has `host_sheet()` and the show has `[book.<language>].notes`, when the PDF is made, then the host page contains the host sheet picture and every note label and text.
17. Given `script.json` has `adapted_from`, when the PDF is made, then the book contains adaptation notes.
18. Given a script with segments, when the PDF is made, then there is a still page for each segment using one still per segment from `Show.stills()`.
19. Given facts with sections, when the PDF is made, then the fact sheet shows each section’s lines and its source’s `url`.
20. Given a fact section without a source URL, when the PDF is made, then the section’s lines are still shown and the book does not fail.
21. Given a PDF of more than one page, when pages are inspected, then each page has a page number.
22. Given content that continues onto a later page, when that later page is inspected, then its heading includes `(continued)`.
23. Given a spoken line near a page boundary, when the PDF is made, then the whole spoken line is kept together on one page.
24. Given a row near a page boundary, when the PDF is made, then the whole row is kept together on one page.
25. Given a source name near a page boundary, when the PDF is made, then the whole source name is kept together on one page.
26. Given any completed page, when the PDF is inspected, then no drawn content runs off the page.
27. Given an episode folder with `timing.json`, when the book is made, then its times come from `timing.apply_timing`; without `timing.json`, its times are estimated.
28. Given the show’s `checks.py` has a callable `describe(card, language)`, when a segment card is rendered, then the PDF uses that description.
29. Given the show’s `checks.py` has no callable `describe`, when a segment card is rendered, then the PDF uses the card’s texts.
30. Given text whose chosen font lacks a letter, when the PDF is made, then the PDF simplifies that unsupported letter while `script.md` keeps the original text.
31. Given a bad episode folder or unreadable episode data, when `book.make(show, folder)` runs, then it raises `ValueError`.
32. Given a required font is missing, when `book.make(show, folder)` runs, then it raises `OSError` whose message names the missing font’s package.
33. Given `made` data, when `episode.report(show, made, out_dir, links=None, skipped=())` completes, then it writes `title.txt`, `pr.md`, `report.md` and `summary.md` in `out_dir`.
34. Given `episode.report(...)` returns a title, when `title.txt` is read, then it contains that returned title.
35. Given books and scripts for one or more languages, when `pr.md`, `report.md` and `summary.md` are written, then each contains the cover and every language’s logline.
36. Given one or more languages, when the last three report files are written, then each contains one table whose columns are the languages and whose rows are `Video`, `Script book`, `Script` and `Read before posting`.
37. Given `links` maps a video file name to a URL, when the Video row is written, then that URL is used as the video address.
38. Given `links` has no mapping for the video file name and `RUN_URL` is set, when the Video row is written, then `RUN_URL` is used as the video address.
39. Given no video address is available, when the Video row is written, then the cell says `not made, see the run`.
40. Given video length and size data, when the Video row is written, then the cell shows both the length and the size.
41. Given a script book PDF and its text, when the `Script book` row is written, then the cell shows the PDF and its text.
42. Given a script with tries and length, when the `Script` row is written, then the cell shows the tries and the length.
43. Given names to read before posting, when the `Read before posting` row is written, then the cell lists those names.
44. Given a failed language in `made.failed`, when the report table is written, then that language has a column and its problems are shown.
45. Given a language for which a book, script or video was not made, when its cell is written, then the cell says `not made, see the run`.
46. Given script text containing a Markdown comment, tag, link or mention, when the last three report files are written, then that script text is escaped so it cannot act as a comment, tag, link or mention.
47. Given `made.marker`, when `pr.md`, `report.md` and `summary.md` are written, then the marker is the last non-whitespace content in each.
48. Given `REPO`, `REF`, `ISSUE`, `RUN_URL` and `PR` are set, when the report is written, then its links are taken from those values.
49. Given `python -m vdlc_shows book --show <show> --episode <episode>`, when the command succeeds, then it calls `book.make` and returns exit code `0`.
50. Given `python -m vdlc_shows report --show <show> --made <made.json> --out-dir <dir>`, when the command succeeds, then it calls `episode.report` and returns exit code `0`.
51. Given the README, when its commands and settings are read, then it documents the `book` and `report` commands and the `[book]` settings `intro`, `notes` and `words`.
52. Given the invented show fixture, when its stage and settings are inspected, then `host_sheet()` returns a picture, `Show.stills()` returns one picture per segment, and `show.toml` defines the book tables used by the tests.
53. Given the settings tests for the fixture, when they run, then they pass without freezing the old `look.MARKER` host sheet or the old still count.
54. Given the existing test suite, when `python -m pytest -q` runs offline, then all existing tests still pass.

## Interfaces
```python
# vdlc_shows/words.py
WORDS  # the English and Chinese wording a book uses around the script
PLACES  # the known {place} names

def fill(text: str, values: dict[str, str]) -> str
def places(text: str) -> list[str]
def reaction(says: str, language: str) -> str
```

```python
# vdlc_shows/settings.py
class Show:
    book  # dict[str, dict]; language -> {"intro": list[str], "notes": dict[str, str], "words": dict[str, str]}; {} when [book] is absent
```

```python
# vdlc_shows/book.py
def make(show: settings.Show, folder: Path) -> tuple[Path, int]
```

```python
# vdlc_shows/episode.py
def report(show: settings.Show, made: dict, out_dir: Path, links: dict[str, str] | None = None, skipped: tuple[str, ...] = ()) -> str
```

```python
# vdlc_shows/checks.py in a show folder (optional)
def describe(card, language) -> str
```

```python
# vdlc_shows/__main__.py
def _book(args: argparse.Namespace) -> int
def _report(args: argparse.Namespace) -> int

# In main(), through command(name, run, text):
# command("book", _book, ...).add_argument("--episode", required=True)
# command("report", _report, ...).add_argument("--made", required=True)
# command("report", _report, ...).add_argument("--out-dir", required=True)
# command("report", _report, ...).add_argument("--links")
# command("report", _report, ...).add_argument("--skipped", action="append")
```

```python
# tests/fixtures/show/stage.py
def host_sheet() -> Image.Image

class Show:
    def stills(self) -> list[Image.Image]  # one picture per script segment
```

```text
# requirements.in
reportlab

# requirements.txt
reportlab==5.1.3
charset-normalizer==3.5.3
```

## Out of scope
- The workflow that runs the new commands; the pipeline’s workflow still comes last.
- Changes to the shows’ own sources, prompts or checks beyond the fixture changes needed by this piece.
- New video, voice, 3D host, posting or films-engine features.
- Any real show content in the engine.

## Open questions
None.
