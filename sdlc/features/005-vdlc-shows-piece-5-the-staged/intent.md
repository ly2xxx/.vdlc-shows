<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-5@50e996b -->
# Intent: VDLC shows piece 5: the staged workflow

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Show operators currently have to coordinate the engine’s separate commands by hand to take a show from story discovery through script, voice, film, book and pull request. That makes the daily run slow and easy to get wrong, and a hung system-package download can hold up a job instead of failing cleanly. One reusable staged workflow is needed so every show gets the same ordered handoff, artifacts and failure reporting.

## Outcome
`.github/workflows/vdlc-github-show.yml` is a reusable `workflow_call` workflow with the design’s string inputs and secrets; it runs the show as ordered jobs for finding stories, writing the script, recording the voice, filming the video, making the script book for each language side by side, opening the pull request and reporting what went wrong after a failure. Work passes between jobs as `work-…` artifacts kept for 1 day with `overwrite`, while videos and books stay for 30 days; every job checks out the engine at `job.workflow_sha` into `.vdlc-engine` and uses the `prepare` and `say-why` composite actions, with only `publish` allowed to write contents. The publish job uses branch `<prefix>/<episode>-<run>.<attempt>`, commits all but WAV and MP4 files, reports on the page and the issue, emails with the books first, and gives the compare link when a pull request is refused. The engine commands report what they made and what failed through `report.say`, `report.output`, the stage outputs and `settings --show`, and `templates/show.yml` remains the show-owned wrapper for its schedule, form, comment trigger, who may pick, concurrency, permissions, named secrets and the engine’s full commit.

## Done when
- `.github/workflows/vdlc-github-show.yml` is a `workflow_call` workflow with string inputs `show` (required), `language`, `issue`, `pick` (default `"1"`) and `note`; secrets `OLLAMA_API_KEY` and optional `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`; jobs `1 · Find the stories`, `2 · Write the script`, `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book`, `6 · Open the pull request`, plus `Report what went wrong` when a job failed or ran out of time.
- `find` is skipped for a comment or a given issue; `write` runs after `find` with stories or alone for a pick; `publish` runs whenever there is a script; `voice`, `film` and `book` use a `fail-fast: false` matrix over `books` named ` (<language>)`, with `film` and `book` needing `voice` and running side by side, and `book` also running without `voice`; `report` names each failed stage and its reason on the page and the issue.
- Work passes as `work-…` artifacts kept for 1 day with `overwrite`; `<prefix>-<episode>-video-<en or zh>` and `-book-…` artifacts stay 30 days.
- Every job checks out the engine at `job.workflow_sha` into `.vdlc-engine` and uses `prepare` (Python, packages, and on request `ffmpeg` and fonts with a time limit and three tries, putting the show’s settings into `GITHUB_ENV`) and `say-why` (the reason for the page and `report`); only `publish` may write contents.
- The engine commands provide `report.say` (prints and adds to `GITHUB_STEP_SUMMARY`), `report.output` (writes `GITHUB_OUTPUT`, several lines too), the stage outputs `stories`, `name`, `books`, `folders` and `problem`, `settings --show` (prints `SHOW_NAME`, `SHOW_PREFIX` and the show’s variables, with `<PREFIX>_LANGUAGE` for the day’s language), `write --issue` (going on to stories 2 and 3 when no script passes or a story’s news can’t be read), `episode.said` and `film.loudness`; `templates/show.yml` carries the show’s hour, form, comment trigger, who may pick, concurrency, permissions, named secrets and the engine’s full commit.
- The existing tests still pass.

## Not in scope
- Moving a show’s schedule, form, comment trigger, who may pick, concurrency, permissions or named secrets into the reusable workflow.
- Changing engine behaviour beyond the command outputs and reporting named in piece 5.
- Changing the shows themselves or the films engine (`ly2xxx/.vdlc-films`).
- 3D hosts, new voices, posting to video sites, and other items the design already excludes.

## Open questions
- What changed in this revision: exact job names, inputs, secrets, matrix, artifact retention, composite actions, engine reporting and template responsibilities now come from the approved piece 5 design; `prepare` retries package installation three times, not twice; the repeated Design section is omitted because the pipeline adds it.
- The design says `templates/show.yml` carries the show-owned trigger, permissions, named secrets and engine commit but does not show the call wiring; assumption: that wiring belongs to the template and is not redefined in this intent.
- No other open questions.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-5`

