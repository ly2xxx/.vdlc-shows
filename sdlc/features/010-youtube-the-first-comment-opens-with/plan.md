<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md@bddf737 -->
## Approach
Add the optional `under` tuple to `Show`, validate it in `settings.py`, thread it through `description` in `youtube.py` so it sits immediately before `sources(facts)` for both episode and Short uploads, and prefix the single existing first-comment call in `_post` with `script["question"]` and one blank line. Update `tests/test_youtube.py` and `README.md` in the same phases. The change is additive: no new public interface, no change to source formatting, and shows without `under` keep their current description exactly.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A show's `show.toml` may include an optional `under` list of text lines, and validation accepts a show with or without it. | 1, 2, 3, 4 | Phase 1 |
| For a newly created YouTube description, every configured `under` line appears before the sources block, and a show without `under` adds no lines. | 5, 6, 7 | Phase 2 |
| For a newly posted public YouTube video, the first comment shows the end-card question, a blank line, then the `Sources:` block with its heading as today. | 8, 9, 10 | Phase 3 |
| The old first-comment assertion in `tests/test_youtube.py` is updated to this shape, and new first-comment tests use that file's `SCRIPT` and `tube`. | 9 | Phase 3 |
| The README documents the `under` setting and the new first-comment order. | 11, 12 | Phase 2 (under) and Phase 3 (comment order) |
| The existing tests still pass. | 13 | Phase 1–3; final `python -m pytest -q` |

## Phase 1: The optional under list in show.toml
<!-- phase: 1 -->
<!-- targets: vdlc_shows/settings.py, tests/test_under.py -->
<!-- frozen: tests/test_settings.py, tests/test_youtube.py, vdlc_shows/youtube.py, README.md, tests/fixtures/** -->

**Goal:** `load` accepts a `show.toml` with no `under`, with `under = []`, or with an ordered list of non-empty text lines, and rejects any other `under` value with a `SettingsError` whose problems name `under`.

**Changes:**
- `vdlc_shows/settings.py`
  - `KEYS`: add `"under"` at the end: `KEYS = ("name", "host", "prefix", "languages", "seconds", "voices", "model", "min_words", "hashtags", "short", "aloud", "book", "under")`.
  - `OPTIONAL`: add `"under"` at the end: `OPTIONAL = ("model", "min_words", "hashtags", "short", "aloud", "book", "under")`.
  - `Show`: add `under: tuple[str, ...] = ()` after `book: dict = field(default_factory=dict)`. The field is a tuple of strings; the default is the empty tuple.
  - `_problems(data: dict) -> list[str]`: after the `hashtags` validation block, add:
    ```python
    if "under" in data and not (isinstance(data["under"], list) and all(_is_text(line) for line in data["under"])):
        problems.append("under must be a list of texts that aren't empty")
    ```
    `_is_text` already returns `isinstance(value, str) and bool(value.strip())`. An empty list passes (`all([])` is `True`); a non-list fails; a list with any non-string, empty string, or whitespace-only string fails. Do not raise here; append to `problems`.
  - `load(folder: Path | str) -> Show`: add `under=tuple(data.get("under", ()))` to the existing `Show(...)` construction. The `tuple` preserves the configured order. The `Show` constructor already accepts the keyword.
- `tests/test_under.py`: new file. Use `tmp_path` so no teardown is needed beyond pytest’s own cleanup. Write a minimal valid show:
  ```python
  from pathlib import Path

  import pytest

  from vdlc_shows.settings import SettingsError, load


  def write_show(tmp_path: Path, under: str = "") -> Path:
      folder = tmp_path / "show"
      folder.mkdir()
      (folder / "show.toml").write_text(
          'name = "Test Night"\n'
          'host = "Pip"\n'
          'prefix = "test-night"\n'
          'languages = ["en"]\n'
          'seconds = [120, 185]\n'
          f"{under}\n"
          "[voices]\n"
          'en = "pip-en"\n',
          encoding="utf-8",
      )
      return folder


  def test_a_show_without_under_has_no_under_lines(tmp_path: Path) -> None:
      show = load(write_show(tmp_path))
      assert show.under == ()


  def test_an_empty_under_list_is_allowed(tmp_path: Path) -> None:
      show = load(write_show(tmp_path, "under = []"))
      assert show.under == ()


  def test_under_lines_are_kept_in_order(tmp_path: Path) -> None:
      show = load(write_show(tmp_path, 'under = ["Subscribe", "Watch the other show"]'))
      assert show.under == ("Subscribe", "Watch the other show")


  @pytest.mark.parametrize(
      "under",
      [
          'under = "Subscribe"',
          'under = ["Subscribe", ""]',
          'under = ["Subscribe", "   "]',
          'under = [1]',
      ],
  )
  def test_a_bad_under_list_names_under(tmp_path: Path, under: str) -> None:
      with pytest.raises(SettingsError) as caught:
          load(write_show(tmp_path, under))
      assert "under must be a list of texts that aren't empty" in caught.value.problems
  ```

**Definition of done:**
- [ ] `tests/test_under.py`, test `test_a_show_without_under_has_no_under_lines`: proves spec behaviour 1. Writes a minimal valid `show.toml` with no `under`, calls `load(folder)`, asserts `show.under == ()`. `tmp_path` cleans up.
- [ ] `tests/test_under.py`, test `test_an_empty_under_list_is_allowed`: proves spec behaviour 2. Same helper with `under = []`; asserts `show.under == ()`.
- [ ] `tests/test_under.py`, test `test_under_lines_are_kept_in_order`: proves spec behaviour 3. Writes `under = ["Subscribe", "Watch the other show"]`; asserts `show.under == ("Subscribe", "Watch the other show")`.
- [ ] `tests/test_under.py`, test `test_a_bad_under_list_names_under`: proves spec behaviour 4. Parametrized over a non-list, an empty line, a whitespace-only line and a non-text line. Uses `pytest.raises(SettingsError)`; asserts `"under must be a list of texts that aren't empty"` is in `caught.value.problems`. `tmp_path` cleans up.
- [ ] `python -m pytest tests/test_under.py tests/test_settings.py -v` exits 0; existing settings tests unchanged.

**Verify:**
```bash
python -m pytest tests/test_under.py tests/test_settings.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Under lines in new YouTube descriptions
<!-- phase: 2 -->
<!-- targets: vdlc_shows/youtube.py, tests/test_youtube.py, README.md -->
<!-- frozen: vdlc_shows/settings.py, tests/test_settings.py, tests/test_under.py, tests/fixtures/** -->

**Goal:** A new episode or Short description for a show with `under` lines contains those lines, in order, on consecutive lines immediately before the `Sources:` block; a show without `under` gets exactly the current description.

**Changes:**
- `vdlc_shows/youtube.py`
  - `description(script: dict, facts: dict, short: bool = False, under: tuple[str, ...] = ()) -> str`: keep the existing parts and order. Build `lines = "\n".join(under)`. When `lines` is non-empty, insert it immediately before the `sources(facts)` part so the final text contains `"<under lines joined by newlines>\n\n<sources(facts)>"`. If the existing implementation builds a list `parts` and returns `"\n\n".join(parts)`, insert `lines` into `parts` immediately before the `sources(facts)` element when `under` is non-empty. If it uses another composition, produce the same output: existing description text, a blank line, the under lines each on its own line, a blank line, then `sources(facts)`. When `under` is empty, the output must be byte-for-byte identical to the current `description(script, facts, short)`.
  - `_post(youtube: YouTube, show: Show, folder: Path, script: dict, facts: dict, channel: str, video: Path | None, there: dict | None, want: Asked) -> str`: every existing call to `description(...)` (the episode upload and the Short upload) gains `under=show.under`. Use a keyword argument so it is not mistaken for `short`. No signature change; `show` is already in scope.
- `tests/test_youtube.py`
  - Add `test_under_lines_come_immediately_before_the_sources(monkeypatch)`: patch `"vdlc_shows.youtube.sources"` to `lambda facts: "Sources:\n- One"`; import `description`; call `description(SCRIPT, {}, under=("Subscribe", "Watch the other show"))`; assert `"Subscribe\nWatch the other show\n\nSources:\n- One" in text` and `text.index("Subscribe") < text.index("Sources:")`. If `description` reads `facts` outside `sources`, pass the same facts object the existing description test uses; the monkeypatch keeps the sources text fixed.
  - Add `test_without_under_no_lines_are_added(monkeypatch)`: same monkeypatch; assert `description(SCRIPT, {}) == description(SCRIPT, {}, under=())` and assert a sentinel such as `"Subscribe"` does not appear in the no-under output.
  - Add `test_a_new_upload_gets_the_under_lines_before_the_sources(tube, folder, episode)`: before posting, replace the first `"[voices]"` in `(folder / "show.toml").read_text(encoding="utf-8")` with `'under = ["Subscribe", "Watch the other show"]\n\n[voices]'`; write it back. Call `post(folder, episode, "/publish")`. Use `seen(tube)` exactly as `test_by_hand_it_can_be_public_at_once` does to find the upload request, and assert the JSON body’s `snippet.description` contains `"Subscribe\nWatch the other show\n\nSources:"`.
  - Add `test_a_new_short_description_gets_the_under_lines(tube, folder, episode, with_short, uploads)`: use the same `show.toml` edit. Call the same helper as `test_a_new_episode_takes_its_short_along_and_only_its_own_word_makes_it_public`. The `uploads` fixture records each `(video, about)`; identify the Short upload by its title ending in `#Shorts` as that existing test does, and assert its `about["snippet"]["description"]` contains `"Subscribe\nWatch the other show\n\nSources:"`.
- `README.md`
  - In the `show.toml` example, after the `# short = 45 ...` line, add:
    ```toml
    # under = ["Subscribe", "Watch the other show"]   # lines a new YouTube description puts before its sources
    ```
  - In the text below the example that explains the settings, add: “`under` is a list of lines that a new YouTube description puts, in order, immediately before the `Sources:` block.”

**Definition of done:**
- [ ] `tests/test_youtube.py`, test `test_under_lines_come_immediately_before_the_sources`: proves spec behaviours 5 and 7 (the same `description` function serves both episode and Short). Monkeypatches `sources`; asserts the exact substring and index order. No teardown beyond pytest’s `monkeypatch`.
- [ ] `tests/test_youtube.py`, test `test_without_under_no_lines_are_added`: proves spec behaviour 6. Same monkeypatch; asserts `description(SCRIPT, {}) == description(SCRIPT, {}, under=())` and that no sentinel line appears.
- [ ] `tests/test_youtube.py`, test `test_a_new_upload_gets_the_under_lines_before_the_sources`: proves spec behaviour 5 through `_post`. Uses `tube`, `folder`, `episode`; edits the temporary `show.toml`; calls `post(folder, episode, "/publish")`; inspects the upload request via the same helper as `test_by_hand_it_can_be_public_at_once`; asserts `snippet.description` contains `"Subscribe\nWatch the other show\n\nSources:"`. Fixtures clean up themselves.
- [ ] `tests/test_youtube.py`, test `test_a_new_short_description_gets_the_under_lines`: proves spec behaviour 7 through the Short upload. Uses `with_short`, `uploads`, `tube`, `folder`, `episode`; edits `show.toml`; calls the existing Short-posting helper; asserts the Short’s `snippet.description` contains the same substring. Fixtures clean up themselves.
- [ ] `README.md` contains the `under` line in the `show.toml` example and the sentence explaining its placement. Check with `grep -n 'under' README.md`.
- [ ] `python -m pytest tests/test_youtube.py -v` exits 0.

**Verify:**
```bash
python -m pytest tests/test_youtube.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: The first comment opens with the end-card question
<!-- phase: 3 -->
<!-- targets: vdlc_shows/youtube.py, tests/test_youtube.py, README.md -->
<!-- frozen: vdlc_shows/settings.py, tests/test_settings.py, tests/test_under.py, tests/fixtures/** -->

**Goal:** A new public video’s first comment is the episode’s end-card question, one blank line, then the existing `Sources:` block; private videos still get no comment; the old assertion is updated and the new tests use `SCRIPT` and `tube`.

**Changes:**
- `vdlc_shows/youtube.py`
  - In `_post`, find the single existing call to `youtube.comment(...)` that posts the first comment. It currently passes `sources(facts)` as the text. Change the third argument to `f"{script['question']}\n\n{sources(facts)}"`. Do not change the existing public condition; do not add a first comment for the Short. If the existing code uses another key for the end-card question, use that key instead of `"question"`; the test `SCRIPT` shows it.
- `tests/test_youtube.py`
  - If `SCRIPT` does not already have a `"question"` key, add one to the module-level `SCRIPT` dict (for example `"question": "What do you think?"`) and use that same value in the assertions.
  - Update the old first-comment assertion in whichever test currently asserts the comment equals `sources(facts)` (likely `test_a_comment_waits_for_a_video_that_is_only_just_public`). Change the expected text to `f"{SCRIPT['question']}\n\n{sources(facts)}"` or the equivalent using the test’s existing facts object and comment-body key.
  - Add `test_the_first_comment_starts_with_the_question(tube, folder, episode)`: call `post(folder, episode, "/publish public")`; capture the comment request using the same helper as the updated assertion; assert the comment text starts with `f"{SCRIPT['question']}\n\n"` and contains `"Sources:"`; if the test has the facts object, assert equality to `f"{SCRIPT['question']}\n\n{sources(facts)}"`.
  - Add `test_the_first_comment_has_no_under_lines(tube, folder, episode)`: insert `under = ["UNDER_SENTINEL"]` before `[voices]` in `(folder / "show.toml")`; call `post(folder, episode, "/publish public")`; capture the comment; assert `"UNDER_SENTINEL" not in text`.
  - Do not modify `test_it_is_private_until_someone_asks_and_never_there_twice`; it already proves no first comment for a non-public video.
- `README.md`
  - Under “Posting to YouTube”, after the reply table, add: “On a new public video, the first comment is the episode’s end-card question, a blank line, then the `Sources:` block, with its heading.”

**Definition of done:**
- [ ] `tests/test_youtube.py`, the old first-comment assertion (in `test_a_comment_waits_for_a_video_that_is_only_just_public` or the test that currently expects the comment to be only the sources) is updated to expect `f"{SCRIPT['question']}\n\n{sources(facts)}"`. This proves spec behaviour 9 and satisfies Done when 4.
- [ ] `tests/test_youtube.py`, test `test_the_first_comment_starts_with_the_question`: uses `tube`, `folder`, `episode`; calls `post(folder, episode, "/publish public")`; captures the comment request via the same helper as the existing first-comment test; asserts the text starts with `f"{SCRIPT['question']}\n\n"` and contains `"Sources:"`; asserts full equality to `f"{SCRIPT['question']}\n\n{sources(facts)}"` when the facts object is available. Proves spec behaviour 9.
- [ ] `tests/test_youtube.py`, test `test_the_first_comment_has_no_under_lines`: uses `tube`, `folder`, `episode`; inserts `under = ["UNDER_SENTINEL"]` into the temporary `show.toml`; publishes public; captures the comment; asserts `"UNDER_SENTINEL" not in text`. Proves spec behaviour 8. Fixtures clean up themselves.
- [ ] Existing `tests/test_youtube.py`, test `test_it_is_private_until_someone_asks_and_never_there_twice` still passes and proves no first comment for a non-public video (spec behaviour 10). Do not change it.
- [ ] `README.md` under “Posting to YouTube” contains the new first-comment order sentence. Check with `grep -n 'end-card question' README.md`.
- [ ] `python -m pytest tests/test_youtube.py -v` exits 0.

**Verify:**
```bash
python -m pytest tests/test_youtube.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Settings validation could wrongly reject `under = []` or a valid list of text lines. Phase 1’s `tests/test_under.py` and the frozen `tests/test_settings.py` catch this.
- The description insertion could add an extra blank line or move existing description parts for shows without `under`. Phase 2’s `test_without_under_no_lines_are_added` and the existing `tests/test_youtube.py` description tests catch this.
- `_post` could pass `show.under` to only one of the two `description` calls, leaving the Short without under-lines. Phase 2’s `test_a_new_short_description_gets_the_under_lines` catches this.
- The first-comment code could use the wrong script key or the test `SCRIPT` could lack the question. Phase 3’s `test_the_first_comment_starts_with_the_question` and the updated old assertion catch this; the key assumption is recorded under Open questions.
- The old first-comment assertion will fail until it is updated in the same phase. Phase 3 updates it before running the verify; the verify catches any mismatch.
- README changes have no code impact; the review gate runs the `grep` checks listed in the phase Definition of done.

## Open questions
- The exact script key for the end-card question is not shown in the supplied facts. Assumption: `script["question"]`. Phase 3 uses that key; if the existing code uses another key, use that key in `_post` and in the new tests, and keep the test `SCRIPT` value under that key. No new public interface is added.
- The exact request-inspection helpers in `tests/test_youtube.py` (`seen(tube)`, `uploads`) and the JSON paths they expose are not shown in the supplied facts. Assumption: follow the existing tests that already assert upload and comment bodies (`test_by_hand_it_can_be_public_at_once`, `test_a_comment_waits_for_a_video_that_is_only_just_public`, `test_a_new_episode_takes_its_short_along_and_only_its_own_word_makes_it_public`), using the same helpers and the same `snippet.description` / comment text keys. This is an implementation detail, not a scope change.
- The README wording is not specified beyond the documented behaviour. Assumption: use the exact example line and sentences given in Phases 2 and 3.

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

