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
