<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-5@4df31d1 -->
## Summary
Adds the reusable `.github/workflows/vdlc-github-show.yml` staged workflow, two composite actions, the engine reporting/output hooks it needs, and `templates/show.yml` as the show-owned wrapper. Show operators get one ordered run from story discovery through pull request, with artifacts, failure reporting and clean handling of missing mail or failed stages.

## Behaviour
1. Given `.github/workflows/vdlc-github-show.yml`, when its `workflow_call` trigger is read, then it declares string inputs `show` (required), `language`, `issue`, `pick` (default `"1"`) and `note`.
2. Given the same workflow, when its `workflow_call` secrets are read, then it declares `OLLAMA_API_KEY` and optional `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` and `MAIL_SERVER`.
3. Given the same workflow, when its jobs are listed, then their IDs and names are `find`/`1 · Find the stories`, `write`/`2 · Write the script`, `voice`/`3 · Record the voice`, `film`/`4 · Film the video`, `book`/`5 · Make the script book`, `publish`/`6 · Open the pull request` and `report`/`Report what went wrong`.
4. Given a run for an issue comment (`github.event_name == 'issue_comment'`) or a non-empty `issue` input, when `find` would run, then it is skipped.
5. Given a run with neither an issue comment nor a non-empty `issue` input, when `find` succeeds with non-empty `stories`, then `write` runs after `find`; given a run for an issue comment or a non-empty `issue` with `pick`, then `write` runs without `find`.
6. Given `write` outputs a non-empty `books` list, when `voice`, `film` and `book` are evaluated, then each uses a `fail-fast: false` matrix over that list.
7. Given a matrix language `<language>`, when the matrix jobs are named, then they include `3 · Record the voice (<language>)`, `4 · Film the video (<language>)` and `5 · Make the script book (<language>)`.
8. Given `voice` succeeds for a language, when the workflow evaluates, then `film` and `book` for that language run after `voice`; given `voice` is skipped or fails, then `book` still runs for that language and `film` does not.
9. Given a job uploads a work artifact, when its upload step is read, then the artifact name starts with `work-`, `retention-days` is `1` and `overwrite` is `true`.
10. Given a video is uploaded, when its upload step is read, then its name is `<prefix>-<episode>-video-<en or zh>` and `retention-days` is `30`; given a book is uploaded, then its name starts with `<prefix>-<episode>-book-` and `retention-days` is `30`.
11. Given any job in `.github/workflows/vdlc-github-show.yml`, when its steps are read, then it checks out `job.workflow_repository` at `job.workflow_sha` into `.vdlc-engine` and invokes the `prepare` and `say-why` composite actions.
12. Given any job other than `publish`, when its permissions are read, then it does not have `contents: write`; `publish` does.
13. Given `prepare` is asked for `ffmpeg` and fonts, when it installs system packages, then it applies a time limit and at most three tries before failing.
14. Given `prepare` completes, when later steps run, then the show’s settings are available through `GITHUB_ENV`, including `SHOW_NAME`, `SHOW_PREFIX` and `<PREFIX>_LANGUAGE` for the day’s language.
15. Given `report.say(text)` is called with `GITHUB_STEP_SUMMARY` set, when it returns, then `text` is printed and appended to the summary file.
16. Given `report.output(name, value)` is called with `GITHUB_OUTPUT` set, when `value` contains several lines, then a valid multiline `GITHUB_OUTPUT` entry for `name` is appended.
17. Given a show folder, when `python -m vdlc_shows settings --show <folder>` runs, then it prints `SHOW_NAME`, `SHOW_PREFIX`, each show variable from `VARIABLES`, and `<PREFIX>_LANGUAGE` for the day’s language.
18. Given `find` succeeds, when it finishes, then it writes `issue` and `stories` to `GITHUB_OUTPUT`; given `write` succeeds, then it writes `name`, `books` and `folders`; given an engine command fails, then it writes `problem`.
19. Given `write --issue FILE` cannot use story 1 because no script passes or its news cannot be read, when it runs, then it tries stories 2 and 3 before stopping.
20. Given `write`, `voice`, `film` or `book` completes, when it reports, then it says what it made through `report.say`.
21. Given a script exists, when `write` finishes, then `publish` runs; and given `publish` runs for episode `<episode>` at run `<run>` and attempt `<attempt>`, then it creates branch `<prefix>/<episode>-<run>.<attempt>`.
22. Given `publish` commits, when it stages files, then it includes all files except WAV and MP4 files; when it reports, then it updates the run page and the issue and sends an email with the books before other attachments.
23. Given a pull request is refused, when `publish` reports, then it gives the compare link.
24. Given any needed job fails or is cancelled, when `report` runs, then it lists each failed stage and its reason on the page and the issue.
25. Given mail secrets are missing or wrong, when an email is attempted, then the run continues and records the mail problem without stopping.
26. Given `templates/show.yml`, when it is read, then it still owns the show’s hour schedule, `workflow_dispatch` form, `issue_comment` trigger, permission check for owner/member/collaborator and `/pick` on a labelled issue, concurrency, permissions, named secrets and the engine’s full commit.
27. Given `.github/actionlint.yaml`, when actionlint reads `job.workflow_repository` or `job.workflow_sha`, then only those two job contexts are allowed.
28. Given the repository test suite, when `python -m pytest -q` runs offline without network access or secrets, then the existing tests and the new workflow, rehearsal and template tests pass.

## Interfaces
- `.github/workflows/vdlc-github-show.yml`: reusable `workflow_call` workflow with string inputs `show` (required), `language`, `issue`, `pick` (default `"1"`), `note`; secrets `OLLAMA_API_KEY`, optional `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`; jobs `find`, `write`, `voice`, `film`, `book`, `publish`, `report` with the display names in Behaviour 3.
- `.github/actions/prepare/action.yml`: composite action used by every job; exact input names and timeout value are not shown in the facts, so see Open questions.
- `.github/actions/say-why/action.yml`: composite action used by every job; exact input and output names are not shown in the facts, so see Open questions.
- `.github/actionlint.yaml`: allows exactly `job.workflow_repository` and `job.workflow_sha`.
- `requirements.in` and `requirements.txt`: add `pyyaml==6.0.5` for tests.
- `templates/show.yml`: show-owned wrapper carrying the schedule, form, comment trigger, who may pick, concurrency, permissions, named secrets and the engine’s full commit.
- `vdlc_shows/report.py`:
```python
def say(text: str) -> None
def output(name: str, value: str) -> None
```
- `vdlc_shows/__main__.py`: add the `settings` command with `--show <folder>`, and add `--issue FILE` to the `write` command. The existing command pattern is `_name(args: argparse.Namespace) -> int`; the design does not show the new handler names, so see Open questions.
- `vdlc_shows/write.py`: `write --issue FILE` must make the existing writer try stories 2 and 3 after story 1 cannot be used; the exact new parameter name and return type are not shown in the facts, so see Open questions.
- `vdlc_shows/episode.py`: `said` is named by the design; its exact parameters and return type are not shown in the facts, so see Open questions.
- `vdlc_shows/film.py`: `loudness(video)` is named by the design; its parameter type and return type are not shown in the facts, so see Open questions.
- Engine output keys: `find` writes `issue`, `stories`; `write` writes `name`, `books`, `folders`; an error writes `problem`.
- Work artifacts: names starting `work-`, kept `1` day, `overwrite: true`. Video artifacts: `<prefix>-<episode>-video-<en or zh>`, kept `30` days. Book artifacts: names starting `<prefix>-<episode>-book-`, kept `30` days.

## Out of scope
- Moving a show’s schedule, form, comment trigger, who may pick, concurrency, permissions or named secrets into the reusable workflow.
- Changing engine behaviour beyond the command outputs and reporting named in piece 5.
- Changing the shows themselves or the films engine (`ly2xxx/.vdlc-films`).
- 3D hosts, new voices, posting to video sites, and other items the design already excludes.

## Open questions
- The composite actions’ input/output names and the `prepare` timeout value are not shown. Assumption: each `action.yml` defines them explicitly, and tests read those files rather than hard-coded names.
- `episode.said` and `film.loudness(video)` are named without signatures or return types. Assumption: their command-level behaviour is specified by the design, and their exact Python signatures are fixed during implementation.
- The exact internal signature for `write.run` after adding `--issue FILE` is not shown. Assumption: the CLI option is the public interface, and the existing writer is extended without renaming public exports.
- The signal for “a comment” is not spelled out beyond `issue_comment`. Assumption: `github.event_name == 'issue_comment'` identifies it.
- `MAIL_PORT` is used by `mail.py` but is not in the piece 5 `workflow_call` secrets list. Assumption: this workflow does not declare `MAIL_PORT`.
- Exact work-artifact suffixes beyond `work-` and exact book suffixes beyond `<prefix>-<episode>-book-` are not shown. Assumption: tests match the stated prefixes and retention, not unstated suffixes.
- `templates/show.yml` call wiring is not shown. Assumption: the call wiring belongs to the template, and the reusable workflow does not carry show-specific triggers, permissions or secrets.
