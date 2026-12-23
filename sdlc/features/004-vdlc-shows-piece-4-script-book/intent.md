<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-4@b03284e -->
# Intent: Script Book and Episode Report

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The people who review a finished episode currently have to read the script as JSON, watch the video, and assemble the posting report by hand from the run, issue and email. This makes review slower and risks missing a language failure, an unchecked fact or a source that should have been read before posting. Both shows need the same readable book and report so every episode can be approved consistently.

## Outcome
Every finished episode can be turned into a printable, source-backed A4 script book in English or Chinese, using the show’s own wording, and into a consistent set of issue, pull-request and email reports showing the video, book, script and review warnings for each language. The book and its wording belong in `book.py` and `words.py`; the report belongs in `episode.py`.

## Done when
- A show can define `[book.en]` and/or `[book.zh]` with `intro`, `notes` and `words`; the engine uses these, reports any other key, and allows shows to omit a language.
- `book --show ... --episode ...` writes `script.md`, `<prefix>-<episode>.pdf` and `cover.jpg` before any one is written, and preserves the approved safe-mode book layout.
- The PDF has an A4 title page, host page with `host_sheet()` and notes, adaptation notes, a still page for each segment, a fact sheet with section lines and source URLs, page numbers, “(continued)” headings, kept-together spoken lines, rows and source names, no overflow, recorded or estimated times, optional `checks.describe`, missing-letter simplification, and the named `ValueError`/`OSError` behavior.
- `report --show ... --made ... --out-dir ... [--links JSON] [--skipped TEXT]...` writes `title.txt`, `pr.md`, `report.md` and `summary.md`; the last three carry the cover, loglines, one table by language for Video, Script book, Script and Read before posting, link/length/size/text/tries data, failed-language problems, “not made, see the run” messages, escaped script text, and the issue/email marker last.
- The `book` and `report` commands are reachable through the CLI, the README documents them and the `[book]` settings, and the invented show’s `host_sheet()`, `stills()`, `show.toml` and affected settings test are updated without freezing the fixture.
- The existing tests still pass.

## Not in scope
- The workflow that runs the new commands; the pipeline’s workflow still comes last.
- Changes to the shows’ own sources, prompts or checks beyond the fixture changes needed by this piece.
- New video, voice, 3D host, posting or films-engine features, and any real show content in the engine.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-4`

