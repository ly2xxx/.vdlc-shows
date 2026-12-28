<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md@09db4f9 -->
## Approach
Add `under` as an optional, validated show setting and thread it through the existing description builder and `_post` path, changing only the insertion point and first-comment text. Each phase adds focused tests: settings validation, description ordering/trimming, `_post` first-comment and `show.under` wiring, then README proof plus the full suite.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A show's `show.toml` may include an optional `under` list of text lines, and validation accepts a show with or without it. | 1, 2, 3, 4, 5 | Phase 1 |
| For a newly created YouTube description, every configured `under` line appears before the sources block. | 6, 7, 9, 10 | Phase 2 |
| For a newly posted public YouTube video, the first comment shows the end-card question first, followed by the source lines. | 11, 12 | Phase 3 |
| A show without `under` still validates and publishes descriptions with no added lines. | 1, 3, 8 | Phase 1 (validation) and Phase 2 (description) |
| The README documents the `under` setting and the new first-comment order. | 13 | Phase 4 |
| The existing tests still pass. | 14 | Phase 4 |

## Phase 1: Settings `under`

<!-- phase: 1 -->
<!-- targets: vdlc_shows/settings.py, tests/test_settings_under.py -->
<!-- frozen: tests/test_settings.py, tests/fixtures/show/show.toml, tests/test_youtube.py, tests/test_youtube_workflow.py -->

**Goal:** `show.toml` accepts an optional `under` list, rejects malformed values with a problem naming `under`, and exposes it as `Show.under`.

**Changes:**
- `vdlc_shows/settings.py`: add `"under"` to `KEYS`; add `"under"` to `OPTIONAL`; append `under: tuple[str, ...] = ()` to `Show` after `book` so existing positional construction keeps its meaning.
- `vdlc_shows/settings.py`, `_problems(data: dict) -> list[str]`: add exactly
  `if "under" in data and not (isinstance(data["under"], list) and all(_is_text(item) for item in data["under"])): problems.append("under must be a list of texts")`.
  This accepts `under = []`, accepts `["Subscribe", "Watch the other show"]`, rejects non-lists, and rejects list items that are not non-empty text.
- `vdlc_shows/settings.py`, `load(folder: Path | str) -> Show`: add `under=tuple(data.get("under", ()))` to the returned `Show(...)` call.
- `tests/test_settings_under.py`: create a new pytest file with a helper `_write_show(folder: Path, under: str | None = None) -> Path` that writes a minimal valid `show.toml`:
  `name = "Test Night"`, `host = "Pip"`, `prefix = "test-night"`, `languages = ["en"]`, `seconds = [120, 185]`, then the optional `under` line before `[voices]`, then `[voices]` with `en = "pip-en"`.
  The helper returns `folder`. Use `tmp_path`; no other teardown is needed.

**Definition of done:**
- [ ] `tests/test_settings_under.py`, test `test_under_defaults_to_empty`: write the minimal show without `under`, call `load(tmp_path)`, assert `show.under == ()`.
- [ ] `tests/test_settings_under.py`, test `test_under_list_is_read_in_order`: write `under = ["Subscribe", "Watch the other show"]`, call `load(tmp_path)`, assert `show.under == ("Subscribe", "Watch the other show")`.
- [ ] `tests/test_settings_under.py`, test `test_empty_under_list_is_allowed`: write `under = []`, call `load(tmp_path)`, assert `show.under == ()`.
- [ ] `tests/test_settings_under.py`, test `test_under_must_be_a_list`: write `under = "Subscribe"`, call `load(tmp_path)` with `pytest.raises(SettingsError) as caught`, assert `any("under" in problem for problem in caught.value.problems)`.
- [ ] `tests/test_settings_under.py`, test `test_under_items_must_be_non_empty_text`, parametrized over TOML literals `""`, `"   "`, and `3`: write `under = [<literal>]`, call `load(tmp_path)` with `pytest.raises(SettingsError) as caught`, assert `any("under" in problem for problem in caught.value.problems)`.

**Verify:**
```bash
python -m pytest tests/test_settings_under.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Description `under` insertion

<!-- phase: 2 -->
<!-- targets: vdlc_shows/youtube.py, tests/test_youtube_under.py -->
<!-- frozen: tests/test_settings.py, tests/test_settings_under.py, tests/fixtures/show/show.toml, tests/test_youtube.py, tests/test_youtube_workflow.py -->

**Goal:** `description` inserts each configured `under` line as one normalised block after the end-card question and immediately before the sources block, or before `MADE_WITH` when there are no sources, including for `short=True` and during source trimming.

**Changes:**
- `vdlc_shows/youtube.py`: change the signature to
  `def description(script: dict, facts: dict, short: bool = False, under: tuple[str, ...] = ()) -> str:`.
- `vdlc_shows/youtube.py`, `description`: build `under_text = "\n".join(_plain(line) for line in under)` only when `under` is non-empty. Insert `under_text` as one block immediately before the existing `Sources:\n{sources(facts)}` block when `sources(facts)` is non-empty, and immediately before `MADE_WITH` when `sources(facts)` is empty. Do not add a `Sources:` header around `under_text`.
- `vdlc_shows/youtube.py`, `description`: keep the existing part order otherwise. Keep the existing trimming logic shortening only source lines; `under_text` is fixed text that must remain in every candidate, including when the description would otherwise exceed `DESCRIPTION`.
- Do not change `_post` in this phase; its existing calls use the default `under=()`, so current publishing behaviour stays unchanged until Phase 3.
- `tests/test_youtube_under.py`: create a new pytest file. Use `_script()` returning:
  `{"title": "Test title", "end_card": ["Why did the chicken cross the road?", "To get to the other side."], "hashtags": [], "about": "A test episode."}`.
  Use `UNDER = ("Subscribe", "Watch the other show")` and `SOURCE = "Source One\nhttps://example.com/one"`. Monkeypatch `vdlc_shows.youtube.sources` with `lambda facts: SOURCE` or `lambda facts: ""`; this avoids depending on the unseen `sources(facts)` body and `facts` shape. Monkeypatch restores automatically; no other teardown is needed.

**Definition of done:**
- [ ] `tests/test_youtube_under.py`, test `test_under_lines_go_between_question_and_sources`: monkeypatch `sources` to return `SOURCE`; call `description(_script(), {}, under=UNDER)`; assert `text.index("Why did the chicken cross the road?") < text.index("Subscribe") < text.index("Watch the other show") < text.index("Source One")`, and assert `"Sources:\n" + SOURCE in text`.
- [ ] `tests/test_youtube_under.py`, test `test_under_lines_go_before_made_with_when_no_sources`: monkeypatch `sources` to return `""`; call `description(_script(), {}, under=UNDER)`; assert `"Sources:" not in text`, and assert `text.index("Why did the chicken cross the road?") < text.index("Subscribe") < text.index("Watch the other show") < text.index(youtube.MADE_WITH)`.
- [ ] `tests/test_youtube_under.py`, test `test_no_under_keeps_existing_order`: monkeypatch `sources` to return `SOURCE`; call `description(_script(), {})`; assert `"Subscribe" not in text` and `"Watch the other show" not in text`, and assert `text.index("Why did the chicken cross the road?") < text.index("Sources:\n" + SOURCE)`.
- [ ] `tests/test_youtube_under.py`, test `test_short_description_has_under_before_sources`: monkeypatch `sources` to return `SOURCE`; call `description(_script(), {}, short=True, under=UNDER)`; assert `text.index("Subscribe") < text.index("Watch the other show") < text.index("Sources:\n" + SOURCE)`.
- [ ] `tests/test_youtube_under.py`, test `test_under_lines_survive_description_trimming`: monkeypatch `sources` to return `"\n".join(f"https://example.com/{i}" for i in range(1000))`; call `description(_script(), {}, under=UNDER)`; assert `len(text) <= youtube.DESCRIPTION`, `"Subscribe" in text`, `"Watch the other show" in text`, and `text.count("https://example.com/") < 1000`.

**Verify:**
```bash
python -m pytest tests/test_youtube_under.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: First comment and `_post` wiring

<!-- phase: 3 -->
<!-- targets: vdlc_shows/youtube.py, tests/test_youtube_post_under.py -->
<!-- frozen: tests/test_settings.py, tests/test_settings_under.py, tests/test_youtube.py, tests/test_youtube_workflow.py, tests/test_youtube_under.py, tests/fixtures/show/show.toml -->

**Goal:** A public episode's newly posted first comment is the first two end-card lines followed by the source lines with no `under`, and every description made by `_post` receives `show.under`.

**Changes:**
- `vdlc_shows/youtube.py`: add private helper
  `def _first_comment(script: dict, facts: dict) -> str:`.
  It returns `"\n".join(_plain(line) for line in script.get("end_card", [])[:2])` when `sources(facts)` is empty, and otherwise that question text plus `"\n\n"` plus `sources(facts)`. It never includes `under` and never adds a `Sources:` header.
- `vdlc_shows/youtube.py`, `_post(...) -> str`: keep the signature exactly as shown in the facts. Change the existing `youtube.comment(...)` call's comment-text argument from the old text (the source text) to `_first_comment(script, facts)`. Keep the video id and channel arguments unchanged.
- `vdlc_shows/youtube.py`, `_post(...)`: add `under=show.under` to every `description(...)` call inside `_post`, preserving any existing `short=` argument. Use `description(script, facts, under=show.under)` or `description(script, facts, short=True, under=show.under)` as appropriate.
- `tests/test_youtube_post_under.py`: create a new pytest file. Import `MagicMock` from `unittest.mock`, `Show` from `vdlc_shows.settings`, and `vdlc_shows.youtube as youtube_module`, plus `asked` and `_first_comment` from `vdlc_shows.youtube`. No threads, servers, or real network calls.
  For `_post` integration, construct `show = Show(folder=tmp_path, name="Test Night", host="Pip", prefix="test-night", languages=("en",), seconds=(120, 185), voices={"en": "pip-en"}, under=("Subscribe", "Watch the other show"))`.
  Use `script = {"title": "Test title", "end_card": ["Question one?", "Question two?", "Ignored?"], "hashtags": [], "about": "A test episode."}` and `facts = {}`.
  Use `want = asked("/publish public")`. Create `video = tmp_path / "video.mp4"` and write `b"video"` to it.
  Use `fake = MagicMock()`, `fake.upload.return_value = "VIDEO_ID"`, `fake.find.return_value = [None]`.
  Monkeypatch `youtube_module.sources` to return `"Source One\nhttps://example.com/one"`, `youtube_module.title` to return `"TITLE"`, `youtube_module._picture` to return `b"picture"`, and `youtube_module._film` to return `video`.
  Monkeypatch `youtube_module.description` with a recorder
  `def fake_description(script, facts, short=False, under=()): calls.append({"short": short, "under": under}); return "DESCRIPTION"`.
  Call `youtube_module._post(fake, show, tmp_path, script, facts, "CHANNEL_ID", video, None, want)`.

**Definition of done:**
- [ ] `tests/test_youtube_post_under.py`, test `test_first_comment_is_question_then_sources`: monkeypatch `youtube_module.sources` to return `"Source One\nhttps://example.com/one"`; assert `_first_comment({"end_card": ["Question one?", "Question two?", "Ignored?"]}, {}) == "Question one?\nQuestion two?\n\nSource One\nhttps://example.com/one"`; assert `"Ignored?" not in text` and `"Sources:" not in text`.
- [ ] `tests/test_youtube_post_under.py`, test `test_first_comment_without_sources_is_question_only`: monkeypatch `youtube_module.sources` to return `""`; assert `_first_comment({"end_card": ["Question one?", "Question two?", "Ignored?"]}, {}) == "Question one?\nQuestion two?"`.
- [ ] `tests/test_youtube_post_under.py`, test `test_post_uses_show_under_for_description`: after the integration call above, assert `calls` is non-empty and every recorded call has `call["under"] == show.under`.
- [ ] `tests/test_youtube_post_under.py`, test `test_post_first_comment_has_question_then_sources_and_no_under`: after the same integration call, build `posted = [call.kwargs.get("text", call.args[2] if len(call.args) > 2 else "") for call in fake.comment.call_args_list]`; assert `"Question one?\nQuestion two?\n\nSource One\nhttps://example.com/one" in posted`; assert every posted text has no `"Subscribe"` and no `"Watch the other show"`.

**Verify:**
```bash
python -m pytest tests/test_youtube_post_under.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: README and full suite

<!-- phase: 4 -->
<!-- targets: README.md, tests/test_readme_under.py -->
<!-- frozen: tests/test_settings.py, tests/test_settings_under.py, tests/test_youtube.py, tests/test_youtube_workflow.py, tests/test_youtube_under.py, tests/test_youtube_post_under.py, tests/fixtures/show/show.toml -->

**Goal:** README documents the optional `under` setting and the new first-comment order, and the full existing suite still passes.

**Changes:**
- `README.md`, inside the `## A show` `show.toml` example, add this exact line in the optional settings block, before the `# model = "..."` line:
  `# under = ["Subscribe", "Watch the other show"]  # lines to put before the sources in each new description`
- `README.md`, inside `## Posting to YouTube`, add this exact sentence after the introductory paragraph and before the reply table:
  `A public episode's first comment starts with the end-card question, then the sources.`
- `tests/test_readme_under.py`: create a new pytest file. Read `Path(__file__).resolve().parents[1] / "README.md"` as UTF-8 text. Assert `'# under = ["Subscribe", "Watch the other show"]' in text` and `"A public episode's first comment starts with the end-card question, then the sources." in text`. No teardown is needed.

**Definition of done:**
- [ ] `tests/test_readme_under.py`, test `test_readme_documents_under_and_first_comment_order`: the two substring assertions above prove spec behaviour 13.
- [ ] The full repository test suite, including every pre-existing test, exits zero under `python -m pytest -q`, proving spec behaviour 14.

**Verify:**
```bash
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Adding `under` to `Show` changes dataclass field order. Appending it after `book` with a default avoids breaking existing positional construction; Phase 1 tests catch settings regressions.
- Description trimming might remove or shorten `under` lines instead of only sources. Phase 2's long-source test catches this.
- `_post` might keep the old source-only first comment or omit `under=show.under` from one description call. Phase 3's `_post` integration test catches both.
- Existing tests may assert the old first-comment text. Phase 3's targeted tests and Phase 4's `python -m pytest -q` catch that.
- README wording could miss the exact documented setting or order. Phase 4's README test catches it.

## Open questions
- The spec and intent assume `under` applies to Short descriptions, does not appear in the first comment, sits immediately before sources (or before `MADE_WITH` when there are no sources), is one show-level list, and does not update existing videos. The plan follows those assumptions.
- The exact `facts` shape accepted by `sources(facts)` is not shown. Phase 2 and Phase 3 tests monkeypatch `vdlc_shows.youtube.sources`, so they do not depend on that shape.
- The first-comment separator is assumed to be a blank line between the end-card question and the source lines, matching the spec's open-question assumption. Phase 3 tests use `"\n\n"`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/010-youtube-the-first-comment-opens-with/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/010-youtube-the-first-comment-opens-with`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

