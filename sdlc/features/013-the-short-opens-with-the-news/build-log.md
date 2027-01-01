# Build log

## Phase 1: The news opens the Short

Status: built.
Files changed: `vdlc_shows/short.py`, `tests/test_short.py`, `tests/test_rehearsal.py`, `README.md`.

A chosen Short begins with part 1, line 1, when that line takes at most 15 seconds and the best clip isn't from part 1 already; the clips of the model and of the fixed rule both go through `opened`. `problem` accepts that line without a laugh, `cut` never makes a Short of the news alone, and the prompt tells the model that the line plays first.

Commands and results:

- `python -m pytest tests/test_short.py`, in two parts: 49 passed. Before the code, 10 of the new tests failed.
- `python -m pytest tests/test_rehearsal.py -k "short or ready"`: 5 passed.
- `ruff check .`: All checks passed.
- A trial on the 30 English episodes of both shows, with their recorded lengths: each Short begins with the first line, has at least one more clip, and is at most 45 seconds.

Deviations from the plan, all in its details of tests and text:

- `test_the_models_ranking_is_kept_without_what_is_no_clip` keeps its old input and expects the design's result. The plan's new input has no refused clip any more, so the test would no longer prove what its name says.
- `test_the_opening_is_refused_when_the_news_is_too_long`: with part 1 emptied, `problem` says "there are no such lines", from its earlier check, not "doesn't end on a line with a laugh".
- `test_a_list_by_hand_plays_as_written` expects `["Two", "One"]`, not "no One": the fixed rule still fills up what a short list leaves, as today, here with the whole clip of part 1 and not with the opening.
- `test_the_news_is_not_put_before_a_part_1_clip` also runs with a whole clip of part 1, and `model` is called, not `model.use`: the fixture gives the function.
- `test_a_hand_written_opening_passes_check` calls `main(["check", …])` like the test beside it.
- `tests/test_rehearsal.py`, `test_the_last_job_the_issue_and_the_pull_request_show_the_same_table`, is updated too, which neither the design nor the plan names: the rehearsal's Short now has three clips, not two, because the news takes less room than a whole clip and the fixed rule fills up. It lasts 42 seconds.
- `README.md` gets the plan's new sentences, but keeps its code marks and link-free wording elsewhere; the plan's text had lost the marks around `script.json`, `"short"` and the command.
