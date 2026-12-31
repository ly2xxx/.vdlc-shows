# Build log

## Phase 1: Ignore command-word punctuation in the Python parser

**Status:** done. **Files changed:** `vdlc_shows/youtube.py`, `tests/test_youtube.py`.

`asked` reads `/publish`, `public`, `short` and `refilm` without the marks `. , ; : ! ?` that directly follow them. So `/publish short public.` makes the Short public, and no longer renames it to "public.".

- `sdlc_stage.py verify --feature 012-publish-ignores-right-after-publish-publ --phase 1`: exit 0, 111 passed. Without the fix, 50 of them fail.
- `ruff check .` (0.17.8): no findings.

**Deviations from the plan:**

- Command words count only before the title, as today. The plan would drop them anywhere in the reply, which `test_what_a_reply_asks_for` forbids: "A public tea" is a title.
- Only the first line of the reply is read, as today. The plan would read all of it, and a signature below would become the title.
- An empty reply is refused with an error, as today, and `test_an_empty_comment_asks_for_nothing` asserts that. The plan and the spec's behaviour 9 suppose an early return that the code doesn't have, and `test_other_words_post_nothing` pins the error.
- More cases in the title and empty-reply tests, such as "Short.ly" and "/publish.public".

## Phase 2: Apply the same rule in the workflow shell

**Status:** done. **Files changed:** `.github/workflows/vdlc-github-youtube.yml`, `tests/test_youtube_workflow.py`.

The step that chooses the video takes the same marks away before its two patterns look for `refilm` and `short`. Python still gets the reply as it was written.

- `sdlc_stage.py verify --feature 012-publish-ignores-right-after-publish-publ --phase 2`: exit 0, 120 passed. Without the fix, 30 of them fail.
- `ruff check .` (0.17.8) and `actionlint`: no findings.

**Deviations from the plan:**

- The step already has the reply's first line in `words` and compares it in lower case, so `wish` is made from that. The plan's `comment` would join all lines into one, and `test_other_replies_do_not_film` forbids that for "/publish\nrefilm".
- `Post it` has no pattern of its own, so it is unchanged.
- One more test, `test_the_shell_and_python_choose_the_same_video`: twelve replies, such as "/publish. public, short! refilm." and "/publish short.ly", for which the shell must choose what `asked` says.

## Phase 3: Document accepted replies and re-run affected existing tests

**Status:** done. **Files changed:** `README.md`, `tests/test_readme.py`.

The README's section on posting to YouTube says which marks are ignored, and that a title keeps its own. A test holds it to that sentence.

- `sdlc_stage.py verify --feature 012-publish-ignores-right-after-publish-publ --phase 3 --full`: exit 0. All three Verify blocks passed, and the whole suite: 983 passed.
- `ruff check .` (0.17.8): no findings.

**Deviations from the plan:** none.
