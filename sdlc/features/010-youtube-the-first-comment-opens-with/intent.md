<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea@b71b97b -->
# Intent: YouTube comment question and description under-lines

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Show owners publishing on YouTube want the first comment to lead with the episode's end-card question and want new descriptions to be able to place their own call-to-action lines, such as subscribe or the other show, before the source links. Today the first comment only carries sources and there is no show setting for those extra lines, so the question and cross-promotion are easy to miss.

## Outcome
New YouTube uploads for a show use an optional `under` list from `show.toml` to put its lines before the sources in the description, and their first comment starts with the end-card question followed by the sources. Shows without `under` continue to publish as before apart from the first-comment order. The setting is documented in README; the publishing behaviour belongs in `vdlc_shows/youtube.py` and the setting in `vdlc_shows/settings.py`.

## Done when
- A show's `show.toml` may include an optional `under` list of text lines, and validation accepts a show with or without it.
- For a newly created YouTube description, every configured `under` line appears before the sources block.
- For a newly posted public YouTube video, the first comment shows the end-card question first, followed by the source lines.
- A show without `under` still validates and publishes descriptions with no added lines.
- The README documents the `under` setting and the new first-comment order.
- The existing tests still pass.

## Not in scope
- Editing descriptions or comments of videos already on YouTube.
- Changing how sources are gathered, formatted or listed.
- Adding per-language `under` lists or other new show settings.
- Changing when a video or its first comment becomes public.
- Changing Short selection, filming or other publishing rules.

## Open questions
- Does `under` also apply to a Short's new description? Assumption: yes, it applies to any new description the YouTube publishing flow makes.
- Should `under` lines also appear in the first comment? Assumption: no, the first comment is the end-card question followed by sources only.
- Where exactly do the `under` lines sit relative to the existing description text? Assumption: the existing description keeps its current order, and the `under` lines sit immediately before the sources.
- Is `under` a single show-level list rather than a list per language? Assumption: one list for the show.
- Are existing videos updated to the new description or comment order? Assumption: no, only newly created descriptions and comments use it.

## Read with this
The idea names these files. Follow them where they are more exact than this intent.
- `README.md`
- `tests/fixtures/show/show.toml`

