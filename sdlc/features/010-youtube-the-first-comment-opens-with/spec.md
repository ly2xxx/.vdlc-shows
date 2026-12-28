<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md@0e6ff74 -->
## Summary
Shows gain an optional `under` list in `show.toml`. New episode and Short descriptions insert those lines before their sources block, and newly posted public episode first comments start with the end-card question before the source lines.

## Behaviour
1. Given a `show.toml` with no `under` key, when `load(folder)` is called, then it returns a `Show` whose `under` is `()` and raises no `SettingsError`.
2. Given a `show.toml` with `under = ["Subscribe", "Watch the other show"]`, when `load(folder)` is called, then `Show.under` is `("Subscribe", "Watch the other show")` in that order.
3. Given a `show.toml` with `under = []`, when `load(folder)` is called, then it returns a `Show` whose `under` is `()` and raises no `SettingsError`.
4. Given a `show.toml` where `under` is not a list, when `load(folder)` is called, then it raises `SettingsError` with a problem naming `under`.
5. Given a `show.toml` where an `under` list item is not non-empty text, when `load(folder)` is called, then it raises `SettingsError` with a problem naming `under`.
6. Given a script with an end-card question, facts with a valid source URL, and non-empty `under`, when `description(script, facts, under=under)` is called, then each `under` line appears after the end-card question and before the first source line.
7. Given facts with no valid source URL and non-empty `under`, when `description(script, facts, under=under)` is called, then the `under` lines appear after the end-card question and before `MADE_WITH`, and the text contains no `Sources:` block.
8. Given no `under`, when `description(script, facts)` is called, then the result contains no added `under` lines and the `Sources:` block follows the end-card question as before.
9. Given `short=True` and non-empty `under`, when `description(script, facts, short=True, under=under)` is called, then each `under` line appears before the `Sources:` block.
10. Given a description that would exceed `DESCRIPTION` because of its sources and has non-empty `under`, when `description` is called, then all `under` lines remain present and the source block is shortened.
11. Given a public episode video with a script, facts, and configured `under`, when `_post` posts the first comment, then the comment starts with the joined first two `end_card` lines and the source lines follow after it, and no `under` line is included.
12. Given facts with no valid source URL, when `_post` posts the first comment for a public episode video, then the comment text is the joined first two `end_card` lines only.
13. Given `README.md`, when inspected, then the `show.toml` settings example contains an optional `under` entry and the `## Posting to YouTube` text says the first comment starts with the end-card question and then the sources.
14. Given the repository's pre-existing tests, when `python -m pytest -q` runs, then they still pass.

## Interfaces
**`vdlc_shows/settings.py`**
- Add `"under"` to `KEYS`.
- Add `"under"` to `OPTIONAL`.
- Add `under: tuple[str, ...] = ()` to `Show`.
- In `_problems(data: dict) -> list[str]`, when `under` is present, require it to be a list whose every item satisfies `_is_text`; otherwise append the problem `under must be a list of texts`.
- In `load(folder: Path | str) -> Show`, populate `Show(under=tuple(data.get("under", ())))`.

**`vdlc_shows/youtube.py`**
- Change `description(script: dict, facts: dict, short: bool = False) -> str` to `description(script: dict, facts: dict, short: bool = False, under: tuple[str, ...] = ()) -> str`.
- `description` preserves its existing part order except that it inserts one block of `under` lines after the end-card question and immediately before the sources block. Each `under` line is normalized with the existing `_plain`. The existing `Sources:` block remains `Sources:\n{sources(facts)}` when sources exist. When sources do not exist, the `under` block still appears before `MADE_WITH`. The existing length trimming continues to shorten only the sources block, not the `under` block.
- `_post(youtube: YouTube, show: Show, folder: Path, script: dict, facts: dict, channel: str, video: Path | None, there: dict | None, want: Asked) -> str` keeps its signature. It passes `show.under` into every `description` call it makes. Its first-comment text is the joined first two `end_card` lines, then `sources(facts)` when present, with no `under` lines, and it passes that text to `YouTube.comment`.
- `publish`, `YouTube.comment`, `sources`, `title`, `Asked`, and `YouTube` keep their existing signatures.

**`README.md`**
- In `## A show`, add an optional `under` entry to the `show.toml` example.
- In `## Posting to YouTube`, state that a public episode's first comment leads with the end-card question and then the sources.

## Out of scope
- Editing descriptions or comments of videos already on YouTube.
- Changing how sources are gathered, formatted or listed, including the return shape of `sources(facts)`.
- Adding per-language `under` lists or any show setting other than `under`.
- Changing when a video or its first comment becomes public.
- Adding a first comment to a video where none was posted before.
- Changing Short selection, filming or other publishing rules.
- Changing title, hashtags, cover, AI label, category, or visibility handling.

## Open questions
- Does `under` apply to Short descriptions? Assumption: yes, it applies to any new description the YouTube publishing flow creates, including `short=True`.
- Do `under` lines appear in the first comment? Assumption: no; the first comment is the end-card question followed by sources only.
- Where do `under` lines sit relative to existing description text? Assumption: after the end-card question and immediately before the sources block, or before `MADE_WITH` when there are no sources.
- Is `under` one show-level list? Assumption: yes, one list for the show, not per language.
- Are existing videos or comments updated? Assumption: no; only newly created descriptions and newly posted first comments use the new order.
- What separates the question from the source lines in the first comment? Assumption: a blank line, matching the existing description block separation, with no `Sources:` header; if there are no sources, the comment is the question alone.
- Is `under = []` valid? Assumption: yes, it is a valid empty list and adds no lines.
- Is there a maximum length for `under`? Assumption: no new maximum is added; existing description trimming removes source lines first, and configured `under` lines are expected to fit within YouTube's `DESCRIPTION` limit.
