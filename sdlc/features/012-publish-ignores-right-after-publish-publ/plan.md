<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md@05997f6 -->
## Approach
Normalize only the command-word tokens in the Python parser and the workflow’s inline shell before matching `/publish`, `public`, `short`, and `refilm`, while keeping the original title text unchanged; then add focused parser tests, a Python-vs-shell parity table, and a README assertion.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A reply exactly `/publish short public.` is interpreted as the same request as `/publish short public`, with no custom title taken from the trailing punctuation. | 1, 2, 3, 4, 5, 6 | Phase 1, Phase 2 |
| A reply with one of `. , ; : ! ?` immediately after `/publish`, `public`, `short`, or `refilm` recognizes that command word as if the punctuation were absent. | 1, 2, 3, 7, 8 | Phase 1, Phase 2 |
| The Python publishing parser and the workflow shell parser agree on those cases. | 8 | Phase 2 |
| `README.md` shows that sentence punctuation immediately after these command words is ignored. | 10 | Phase 3 |
| The existing tests still pass. | Existing `tests/test_youtube.py` and `tests/test_youtube_workflow.py`; final whole-suite verification | Phase 3 |

## Phase 1: Ignore command-word punctuation in the Python parser
<!-- phase: 1 -->
<!-- targets: vdlc_shows/youtube.py, tests/test_youtube.py -->
<!-- frozen: .github/workflows/vdlc-github-youtube.yml, README.md, tests/test_youtube_workflow.py -->

**Goal:** `asked` treats one or more listed punctuation marks immediately after `/publish`, `public`, `short`, or `refilm` as absent, while preserving punctuation in the custom title.

**Changes:**
- `vdlc_shows/youtube.py`: add a private module constant and helper:
  ```python
  _SENTENCE_PUNCTUATION = ".,;:!?"

  def _without_sentence_punctuation(word: str) -> str:
      lower = word.lower()
      for command in ("/publish", "public", "short", "refilm"):
          if lower.startswith(command):
              rest = word[len(command):]
              if rest and all(mark in _SENTENCE_PUNCTUATION for mark in rest):
                  return word[: len(command)]
      return word
  ```
  This strips only when the whole remainder of the token is one or more listed marks. `public.` becomes `public`; `public.extra` stays `public.extra`; `refilmed` stays `refilmed`.
- `vdlc_shows/youtube.py`: change the body of `asked(comment: str) -> Asked` without changing its signature or return type. Keep the existing empty-comment early return. Split the comment into `words = comment.split()`. Build a parallel matching list:
  ```python
  matched = [_without_sentence_punctuation(word) for word in words]
  ```
  Use `matched` for command recognition: `matched[0].lower() == "/publish"`; for `matched[1:]`, compare lowercased values to `"public"`, `"short"`, and `"refilm"`. Build the custom title from the original `words` tokens, skipping only the indices whose `matched` token is one of those command flags; join with single spaces. Do not lowercase, strip, or otherwise alter title tokens. Construct `Asked` exactly as the current code does, with the same existing field names and defaults; add no public names and rename no fields.
- `tests/test_youtube.py`: add these tests.
  - `test_one_sentence_mark_after_a_command_word_is_ignored`, parametrized over `mark` in `[".", ",", ";", ":", "!", "?"]` and `bare` in `["/publish", "/publish public", "/publish short", "/publish refilm"]`; assert `asked(bare + mark) == asked(bare)`.
  - `test_several_sentence_marks_after_a_command_word_are_ignored`, parametrized over `marks` in `["..", ",,", ".;", ":!", "??", ".:!?"]` and the same `bare` list; assert `asked(bare + marks) == asked(bare)`.
  - `test_a_full_stop_after_short_public_is_not_a_title`: assert `asked("/publish short public.") == asked("/publish short public")`.
  - `test_a_title_after_public_command_is_unchanged`: assert `asked("/publish public. A title") == asked("/publish public A title")`.
  - `test_punctuation_after_a_custom_title_is_kept`: assert `asked("/publish public A title.").title == "A title."` using the existing title field that `test_what_a_reply_asks_for` already checks; do not add a field.
  - `test_an_empty_comment_asks_for_nothing`: assert `asked("") == asked("not a publish reply")`.

**Definition of done:**
- [ ] `tests/test_youtube.py`, `test_one_sentence_mark_after_a_command_word_is_ignored`: proves single listed marks after each command word are ignored; asserts full `Asked` equality against the unpunctuated comment.
- [ ] `tests/test_youtube.py`, `test_several_sentence_marks_after_a_command_word_are_ignored`: proves consecutive listed marks are all ignored; asserts full `Asked` equality.
- [ ] `tests/test_youtube.py`, `test_a_full_stop_after_short_public_is_not_a_title`: proves exact `/publish short public.` equals `/publish short public`.
- [ ] `tests/test_youtube.py`, `test_a_title_after_public_command_is_unchanged`: proves `/publish public. A title` equals `/publish public A title`.
- [ ] `tests/test_youtube.py`, `test_punctuation_after_a_custom_title_is_kept`: proves `/publish public A title.` keeps title `A title.`.
- [ ] `tests/test_youtube.py`, `test_an_empty_comment_asks_for_nothing`: proves an empty comment asks for nothing, same as any non-publish comment.
- [ ] Observable check: the existing `tests/test_youtube.py` suite still passes.

**Verify:**
```bash
python -m pytest tests/test_youtube.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Apply the same rule in the workflow shell
<!-- phase: 2 -->
<!-- targets: .github/workflows/vdlc-github-youtube.yml, tests/test_youtube_workflow.py -->
<!-- frozen: vdlc_shows/youtube.py, tests/test_youtube.py, README.md -->

**Goal:** The `"Get the episode and its video"` shell makes the same `film` and `short` decisions as `asked` for the listed punctuation, and `"Post it"` still passes the raw comment through unchanged.

**Changes:**
- `.github/workflows/vdlc-github-youtube.yml`, `"Get the episode and its video"` `run` script: replace the existing lowercased-comment assignment with two variables, or add these if no equivalent exists:
  ```bash
  comment="$(printf '%s' "${COMMENT:-}" | tr -d '\r' | tr '\n' ' ' | tr '[:upper:]' '[:lower:]')"
  wish="$(printf '%s' "$comment" | sed -E 's@(^|[[:space:]])(/publish|public|short|refilm)[.,;:!?]+@\1\2@g')"
  ```
  Use `$wish` in every command-word test for `/publish`, `public`, `short`, and `refilm`. Leave any non-command use of the comment text alone. The `sed` expression removes one or more listed marks immediately after those words and leaves punctuation after a custom title untouched.
- `.github/workflows/vdlc-github-youtube.yml`, `"Post it"` `run` script: keep `--comment="${COMMENT:-}"` exactly raw. If `Post it` has any inline `case` or `[[ ... ]]` test against `COMMENT` for `public`, `short`, `refilm`, or `/publish`, add the same `wish` normalization and use `$wish` only for those tests.
- `tests/test_youtube_workflow.py`: add `from vdlc_shows.youtube import asked` at the top and add these tests.
  - Define `VIDEO = {"id": 2, "name": f"test-night-{NAME}-video-en", "expired": False}` near `SHORT`.
  - `test_a_full_stop_after_short_public_does_not_add_a_video`: call `artifacts(studio / "gh", SHORT)`. Compare `find(studio, COMMENT="/publish short public.")` with `find(studio, COMMENT="/publish short public")`. Assert both are `(0, ...)`, both output dictionaries have exactly `{"folder", "short"}`, `"folder"` is `f"shows/my/episodes/{NAME}"`, `Path(out["short"]).name == f"test-night-{NAME}-short.mp4"`, and `"video" not in marked`.
  - `test_a_full_stop_after_refilm_needs_no_video`: call `artifacts(studio / "gh")`. Compare `find(studio, COMMENT="/publish refilm.")` with `find(studio, COMMENT="/publish refilm")`. Assert both equal `(0, {"folder": f"shows/my/episodes/{NAME}", "film": "true"})`.
  - `test_one_punctuation_mark_after_each_command_word_matches_python`: parametrize `mark` over `[".", ",", ";", ":", "!", "?"]` and `(bare, artifact)` over `[("/publish", VIDEO), ("/publish public", VIDEO), ("/publish short", SHORT), ("/publish refilm", None)]`. For each case call `artifacts(studio / "gh", artifact)` or `artifacts(studio / "gh")` when `artifact is None`. Assert `asked(bare + mark) == asked(bare)` and `find(studio, COMMENT=bare + mark) == find(studio, COMMENT=bare)`.
  - `test_several_punctuation_marks_after_a_command_word_match_python`: same parametrization but use `marks` in `["..", ",,", ".;", ":!", "??", ".:!?"]`; assert the same two equalities with `bare + marks`.
  - Extend existing `test_the_command_gets_the_wish_and_the_files` parametrization with `({"COMMENT": "/publish public A title.", "VIDEO": "v.mp4"}, "--comment=/publish public A title. --video v.mp4")`, proving `"Post it"` does not normalize the comment it passes to Python.

**Definition of done:**
- [ ] `tests/test_youtube_workflow.py`, `test_a_full_stop_after_short_public_does_not_add_a_video`: proves `/publish short public.` produces the same `folder` and `short` outputs as `/publish short public`, with no `video`.
- [ ] `tests/test_youtube_workflow.py`, `test_a_full_stop_after_refilm_needs_no_video`: proves `/publish refilm.` produces the same `folder` and `film=true` as `/publish refilm`.
- [ ] `tests/test_youtube_workflow.py`, `test_one_punctuation_mark_after_each_command_word_matches_python`: proves every listed mark after every named command word is read the same by `asked` and the workflow shell.
- [ ] `tests/test_youtube_workflow.py`, `test_several_punctuation_marks_after_a_command_word_match_python`: proves multiple consecutive marks are ignored by both parsers.
- [ ] `tests/test_youtube_workflow.py`, extended `test_the_command_gets_the_wish_and_the_files`: proves the raw comment, including punctuation after a custom title, reaches the Python command unchanged.
- [ ] Observable check: the existing `tests/test_youtube_workflow.py` suite still passes.

**Verify:**
```bash
python -m pytest tests/test_youtube_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Document accepted replies and re-run affected existing tests
<!-- phase: 3 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc_shows/youtube.py, .github/workflows/vdlc-github-youtube.yml, tests/test_youtube.py, tests/test_youtube_workflow.py -->

**Goal:** `README.md` states the accepted punctuation rule, and a README test proves the `## Posting to YouTube` section documents it.

**Changes:**
- `README.md`: in `## Posting to YouTube`, after the reply table, add exactly this sentence:
  `One or more of the marks `. , ; : ! ?` immediately after `/publish`, `public`, `short`, or `refilm` are ignored; punctuation after a custom title is kept.`
  Do not change any other documented behaviour.
- `tests/test_readme.py`: new file using `pathlib`. Add:
  ```python
  from pathlib import Path

  ROOT = Path(__file__).resolve().parents[1]

  def test_posting_to_youtube_documents_ignored_punctuation():
      readme = (ROOT / "README.md").read_text(encoding="utf-8")
      section = readme.split("## Posting to YouTube", 1)[1].split("\n## ", 1)[0]
      assert (
          "One or more of the marks `. , ; : ! ?` immediately after `/publish`, "
          "`public`, `short`, or `refilm` are ignored; punctuation after a custom "
          "title is kept."
      ) in section
  ```

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_posting_to_youtube_documents_ignored_punctuation`: extracts the `## Posting to YouTube` section and asserts the exact sentence documenting ignored punctuation and preserved title punctuation.
- [ ] Observable check: the affected existing tests still pass alongside the new README test.

**Verify:**
```bash
python -m pytest tests/test_readme.py tests/test_youtube.py tests/test_youtube_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The Python helper could strip punctuation from a title token that happens to equal a command word plus punctuation. The title-preservation test and existing `test_what_a_reply_asks_for` cases catch this in Phase 1.
- The shell `sed` expression could be too broad, too narrow, or accidentally applied to the raw `--comment` argument. The parity table, exact `/publish short public.` test, `/publish refilm.` test, and Post-it pass-through case catch this in Phase 2.
- The shell could normalize case differently from Python. The existing uppercase workflow tests and the parity table catch this in Phase 2.
- The README test could drift from the exact sentence. Keeping the sentence in both the phase changes and the test assertion makes the mismatch visible in Phase 3.
- The existing `Asked` title field name is not shown in the facts. If it is not `.title`, the Phase 1 title-preservation test must use the existing field that `test_what_a_reply_asks_for` already checks; otherwise Phase 1 fails immediately.

## Open questions
- The facts do not show the fields of `Asked`. The plan’s title-preservation test names the existing title field `.title`; if the code uses another name, use the field that `test_what_a_reply_asks_for` already checks. The parser change adds no fields and renames nothing.
- The plan assumes `"Get the episode and its video"` is the only shell that derives command words from `COMMENT`, and that `"Post it"` passes the raw comment through `--comment`. If another inline shell command-word match exists, apply the same `wish` normalization and extend the Phase 2 parity test to it.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/012-publish-ignores-right-after-publish-publ/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/012-publish-ignores-right-after-publish-publ`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

