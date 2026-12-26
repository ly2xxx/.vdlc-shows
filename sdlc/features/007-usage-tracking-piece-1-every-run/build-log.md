# Build log

## Phase 1: Add the usage notice

Status: done.

Files: `LICENSING.md`, `README.md`, `templates/show.yml`, `tests/test_project.py`.

The notice says what each run reports. The README's Licence section and the opening comment of the workflow that a show copies link it. Nothing is reported yet.

- `python -m pytest tests/test_project.py tests/test_template.py -v`: 26 passed.

Deviations: none.

## Phase 2: Report each show run

Status: done.

Files: `.github/workflows/vdlc-github-show.yml`, `tests/test_workflow.py`, `tests/test_rehearsal.py`.

The first step of `find`, and of `write` when `find` was skipped, sends the repository's name and `vdlc` once, and goes on with a warning when that fails. The rehearsals have a stand-in `curl`, so no test sends a real report.

- `python -m pytest tests/test_workflow.py tests/test_rehearsal.py tests/test_youtube_workflow.py -v`: 79 passed.
- `git diff --exit-code` of `vdlc-github-youtube.yml` against the approved tag: no change.
- The full check (`--full`): the whole suite 646 passed, both phases passed.

Deviations, in the tests only:

- The stand-in's record is read with `told("curl.txt")`, not `told("curl")`: `told` takes the file's name.
- The stand-in's script has no first line of its own, because the dictionary's loop writes one for every stand-in.
