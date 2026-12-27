# Build log

## Phase 1: RAG (chapter 6): the fact behind every line.

Status: done.

Files: `vdlc_shows/sourced.py`, `vdlc_shows/record.py`, `vdlc_shows/trace.py`, `vdlc_shows/write.py`, `README.md`, `tests/test_sourced.py`, `tests/test_write.py`, `tests/test_record.py`.

`sourced.py` numbers the facts, asks the model which of them stand behind each line about the news, and keeps only what exists. `write` asks this once for each finished set, and only when notes are saved; the set itself is never changed or refused.

- `python -m pytest tests/test_sourced.py tests/test_write.py tests/test_record.py -v`: 78 passed.

Deviations:

- The question has a span of its own, "Name the facts", inside the story's span, and the evidence and its two rules are there and not on "Try 1". So the time and tokens of the question are its own, and a failed question doesn't make a passed try look failed. The test keeps the plan's name.
- `sourced.evidence` records the evidence and the two rules itself, on the step that is open, so `trace.record_evidence` is not needed.
- `sourced.evidence` also catches its own failures, whatever they are, with one warning. So `write` has no second net around it.
- `trace.saving()` says whether this command really saves, not whether `RUN_NOTES` is set: when the folder can't be written, nothing extra is asked either.
- `sourced.prompt(script, facts)` and `_evidence(answer, script, facts)` are functions of their own, so that what is asked and what is believed can be read and tested apart.

## Phase 2: OpenTelemetry (chapter 8): one trace from every machine's notes.

Status: done.

Files: `vdlc_shows/trace.py`, `vdlc_shows/record.py`, `vdlc_shows/page.py`, `vdlc_shows/__main__.py`, `vdlc_shows/episode.py`, `README.md`, `tests/test_page.py`, `tests/test_trace.py`, `tests/test_episode.py`, `tests/test_project.py`.

`trace.join` makes one `record.Run` from the notes of all jobs, and the command `trace` writes it beside the first script as `run.json`, with `how-it-was-made.md` from the new `page.py`, which `episode.report` links under its table. Each command also leaves a short version of its notes, ready for a comment.

- `python -m pytest tests/test_page.py tests/test_trace.py tests/test_episode.py tests/test_project.py -v`: 69 passed.

Deviations:

- `short_version` is in `page.py`, as in the design, beside the page that it shortens, and so are its tests. `trace.py` saves the short version whenever it saves the notes, so a step that is stopped has one too, and `save_short_versions` is not needed.
- Notes with another trace id count as unreadable: they are from another run. When no file can be read, `join` is an error, because a page of nothing would mislead.
- The span "Episode" has the id that the commands' spans already name as their parent (the first 16 digits of the trace id), not a random one, so the tree holds together. Its status is OK: what went wrong is said by the steps.
- When `trace` fails, the command ends with an error like every other command, and the workflow turns that into a warning (phase 3). It doesn't end with 0, which would hide it from someone who runs it by hand.
- `--notes` must be given: a default could join the notes of another run without a word.
- `page` reads `script.json` and `facts.json` from the folders in `books` itself.
- The page's headings are "The steps", "Why this story", "The tries of the script", "Where each line comes from", "The Short", "What the model was asked" and "What is left out". A part with nothing in it is left out.
- An unreadable answer to a private question is saved as `null`, the same as no answer. Its length was never saved; the question's length and fingerprint stay, as in piece 1.
- `record.wrong` no longer starts with ": " for a file that is no JSON at all, where there is no field to name.

## Phase 3: OpenTelemetry (chapter 8): the notes travel with the run.

Status: done.

Files: `.github/workflows/vdlc-github-show.yml`, `README.md`, `tests/actions.py`, `tests/stand_in.py`, `tests/test_workflow.py`, `tests/test_rehearsal.py`.

Each stage's job hands its notes on, also after a failure, and the last job makes the trace and the page of them before it opens the pull request. When no pull request opens, the comment that says what went wrong has the short version of every step, folded.

- `python -m pytest tests/test_workflow.py tests/test_rehearsal.py -v`: 57 passed.
- The pipeline's check with `--full`: the Verify blocks of all three phases passed. The whole suite: 832 passed, 3 failed, all three only because this machine has no `misaki` and no `markdown` (`test_aloud.py` twice, `test_mail.py` once). They failed the same way before this work; GitHub's checks install both.

Deviations:

- The artifacts are named `work-trace-find`, `work-trace-write`, `work-trace-voice-<language>` and so on. With only the job's name, as in the plan, the English and the Chinese job would overwrite each other's notes.
- `RUN_NOTES` is set once, for the whole workflow, and not in each job. The jobs that make nothing (`publish`, `report`) save no notes, because only the seven commands of an episode do.
- Notes are in the folder `run-notes` inside the artifact, so that they can't mix with an episode's files when `publish` gets everything at once.
- `trace` is followed by `|| echo "::warning …"` and has no `continue-on-error` beside it: the step then is green with a warning that says what is missing. The rehearsal "no page" ends the command early and shows that the pull request opens all the same.
- `Get the notes` in the reporting job has `continue-on-error`: without the notes the reason still reaches the issue.
- The fold in the comment is called "What each step did", which says more to a reader than "Run notes", and holds at most 45,000 letters.
- `tests/actions.py` already knew `continue-on-error`. New are `always()` and `if-no-files-found: ignore`; the runs of `test_rehearsal.py` use both after real failures, so there are no extra workflows only to test them.
- The stand-in model names one line without a fact and one fact that doesn't exist, too, so that a whole run shows how both are handled.

