<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,intent.md@15b976c -->
# Intent: YouTube first-comment question and description under-lines

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Show owners publishing on YouTube want the first comment to lead with the episode's end-card question and want new descriptions to be able to place their own call-to-action lines, such as subscribe or the other show, before the source links. Today the first comment only carries sources and there is no show setting for those extra lines, so the question and cross-promotion are easy to miss.

## Outcome
New YouTube uploads for a show use an optional `under` list from `show.toml` to put its lines before the sources in the description, and their first comment shows the end-card question, a blank line, then the `Sources:` block with its heading as today. Shows without `under` continue to publish as before apart from the first-comment order. The setting is documented in README; the publishing behaviour belongs in `vdlc_shows/youtube.py` and the setting in `vdlc_shows/settings.py`, with the first-comment tests in `tests/test_youtube.py`.

## Done when
- A show's `show.toml` may include an optional `under` list of text lines, and validation accepts a show with or without it.
- For a newly created YouTube description, every configured `under` line appears before the sources block, and a show without `under` adds no lines.
- For a newly posted public YouTube video, the first comment shows the end-card question, a blank line, then the `Sources:` block with its heading as today.
- The old first-comment assertion in `tests/test_youtube.py` is updated to this shape, and new first-comment tests use that file's `SCRIPT` and `tube`.
- The README documents the `under` setting and the new first-comment order.
- The existing tests still pass.

## Not in scope
- Editing descriptions or comments of videos already on YouTube.
- Changing how sources are gathered, formatted or listed, or the `Sources:` block's own shape.
- Adding per-language `under` lists or other new show settings.
- Changing when a video or its first comment becomes public.
- Changing Short selection, filming or other publishing rules.

## Open questions
- **Changed from the previous intent:** the first comment is now the end-card question, a blank line, then the `Sources:` block with its heading as today (not only the source lines), and the old assertion in `tests/test_youtube.py` is updated with new tests there using its `SCRIPT` and `tube`; the rest of the previous intent is unchanged.
- Does `under` also apply to a Short's new description? Assumption: yes, it applies to any new description the YouTube publishing flow makes.
- Should `under` lines also appear in the first comment? Assumption: no, the first comment is the end-card question, a blank line and the `Sources:` block only.
- Where exactly do the `under` lines sit relative to the existing description text? Assumption: the existing description keeps its current order, and the `under` lines sit immediately before the sources.
- Is `under` a single show-level list rather than a list per language? Assumption: one list for the show.
- Are existing videos updated to the new description or comment order? Assumption: no, only newly created descriptions and comments use it.

## Read with this
The idea names these files. Follow them where they are more exact than this intent.
- `README.md`

