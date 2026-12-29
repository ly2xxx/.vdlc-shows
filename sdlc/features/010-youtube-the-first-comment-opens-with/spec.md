<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md@1f7c0b1 -->
## Summary
Adds an optional show-level `under` list to `show.toml` so newly created YouTube descriptions can put configured call-to-action lines immediately before the existing `Sources:` block. Also changes the first comment on newly posted public videos to lead with the episode's end-card question, a blank line, then the existing `Sources:` block; shows without `under` publish as before apart from that first-comment order.

## Behaviour
1. Given a `show.toml` without `under`, when the show settings load, then validation succeeds and the show has no under-lines.
2. Given a `show.toml` with `under = []`, when the show settings load, then validation succeeds and the show has no under-lines.
3. Given a `show.toml` with `under` containing one or more non-empty text lines, when the show settings load, then validation succeeds and the lines are kept in configured order.
4. Given a `show.toml` where `under` is not a list, or contains an empty or whitespace-only line, when the show settings load, then a `SettingsError` is raised and its problems name `under`.
5. Given a show with one or more `under` lines, when a new YouTube description is created by the publishing flow, then every under-line appears in configured order after the existing description text and immediately before the `Sources:` block.
6. Given a show without `under`, or with `under = []`, when a new YouTube description is created by the publishing flow, then no under-lines are added.
7. Given a show with `under`, when a new Short description is created by the YouTube publishing flow, then the same under-lines are placed immediately before the `Sources:` block.
8. Given a show with `under`, when a newly posted public video's first comment is posted, then the first comment does not include the under-lines.
9. Given a newly posted public YouTube video, when its first comment is posted, then the comment text is the episode's end-card question, then one blank line, then the existing `Sources:` block including its heading.
10. Given a video that is not public, when the publishing flow runs, then no first comment is posted, as today.
11. Given the README, when a show owner reads the `show.toml` settings documentation, then the optional `under` list is documented.
12. Given the README, when a show owner reads the YouTube posting documentation, then the new first-comment order is documented.
13. Given the existing test suite plus the updated first-comment tests, when tests run without network access, secrets or manual steps, then all tests pass.

## Interfaces
In `vdlc_shows/settings.py`:

- `Show`: add field `under: tuple[str, ...] = ()`.
- `KEYS`: add `"under"`.
- `OPTIONAL`: add `"under"`.
- `_problems(data: dict) -> list[str]`: no signature change; add validation that `under`, when present, is a list of non-empty text lines.
- `load(folder: Path | str) -> Show`: no signature change; construct `Show(..., under=tuple(data.get("under", ())))`.

In `vdlc_shows/youtube.py`:

- `description(script: dict, facts: dict, short: bool = False, under: tuple[str, ...] = ()) -> str`: add the `under` parameter after `short`; existing calls remain valid.
- `YouTube.comment(video: str, channel: str, text: str) -> None`: unchanged; `_post` supplies the new first-comment text.
- `_post(...) -> str`: unchanged signature; pass `show.under` into `description`, and post the first comment as the end-card question, one blank line, then `sources(facts)`.

In `tests/test_youtube.py`:

- Update the existing first-comment assertion to the new shape.
- Add first-comment tests using that file's existing `SCRIPT` and `tube`.

In `README.md`:

- Document the optional `under` list in the `show.toml` example and text.
- Document the new first-comment order under YouTube posting.

## Out of scope
- Editing descriptions or comments of videos already on YouTube.
- Changing how sources are gathered, formatted or listed, or changing the `Sources:` block's own shape.
- Adding per-language `under` lists or any other new show settings.
- Changing when a video or its first comment becomes public.
- Changing Short selection, filming or other publishing rules.
- Adding under-lines to the first comment.

## Open questions
- The exact script value or field that holds the end-card question is not shown in the supplied facts. Assumption: `_post` can obtain it from the existing `script` argument, and no new public interface is added for it.
- `under` on a Short's new description: assumption yes, it applies to any new description made by the YouTube publishing flow.
- `under` in the first comment: assumption no; the first comment is only the end-card question, a blank line, and the `Sources:` block.
- Placement of `under` lines: assumption they sit immediately before the sources block, after the existing description text, with the rest of the description order unchanged.
- Scope of `under`: assumption it is one show-level list, not a list per language.
- Existing videos and comments: assumption they are not updated; only newly created descriptions and comments use the new behaviour.
- Empty or whitespace-only `under` lines: assumption they are invalid, matching the existing treatment of required text settings; `under = []` is valid.
