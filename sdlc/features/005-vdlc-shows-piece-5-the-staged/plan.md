<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-5@2d619b6 -->
## Approach
Add the engine’s reporting/settings hooks first, then the reusable workflow and composite actions that call them, then an offline rehearsal that runs the workflow shell with git and a fake `gh`, and finally the show-owned template and README. Every phase is proven by pytest files named in its own Verify block.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `.github/workflows/vdlc-github-show.yml` is a `workflow_call` workflow with string inputs `show` (required), `language`, `issue`, `pick` (default `"1"`) and `note`; secrets `OLLAMA_API_KEY` and optional `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`; jobs `1 · Find the stories`, `2 · Write the script`, `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book`, `6 · Open the pull request`, plus `Report what went wrong` when a job failed or ran out of time. | 1, 2, 3 | 2 |
| `find` is skipped for a comment or a given issue; `write` runs after `find` with stories or alone for a pick; `publish` runs whenever there is a script; `voice`, `film` and `book` use a `fail-fast: false` matrix over `books` named ` (<language>)`, with `film` and `book` needing `voice` and running side by side, and `book` also running without `voice`; `report` names each failed stage and its reason on the page and the issue. | 4, 5, 6, 7, 8, 21, 24 | 2 |
| Work passes as `work-…` artifacts kept for 1 day with `overwrite`; `<prefix>-<episode>-video-<en or zh>` and `-book-…` artifacts stay 30 days. | 9, 10 | 2 |
| Every job checks out the engine at `job.workflow_sha` into `.vdlc-engine` and uses `prepare` (Python, packages, and on request `ffmpeg` and fonts with a time limit and three tries, putting the show’s settings into `GITHUB_ENV`) and `say-why` (the reason for the page and `report`); only `publish` may write contents. | 11, 12, 13, 14 | 2 |
| The engine commands provide `report.say` (prints and adds to `GITHUB_STEP_SUMMARY`), `report.output` (writes `GITHUB_OUTPUT`, several lines too), the stage outputs `stories`, `name`, `books`, `folders` and `problem`, `settings --show` (prints `SHOW_NAME`, `SHOW_PREFIX` and the show’s variables, with `<PREFIX>_LANGUAGE` for the day’s language), `write --issue` (going on to stories 2 and 3 when no script passes or a story’s news can’t be read), `episode.said` and `film.loudness`; `templates/show.yml` carries the show’s hour, form, comment trigger, who may pick, concurrency, permissions, named secrets and the engine’s full commit. | 15, 16, 17, 18, 19, 20, 22, 23, 25, 26 | 1, 2, 4 |
| The existing tests still pass. | 27, 28 | 1–4 |

## Phase 1: Engine reports what it made and what failed
<!-- phase: 1 -->
<!-- targets: vdlc_shows/report.py, vdlc_shows/settings.py, vdlc_shows/topics.py, vdlc_shows/write.py, vdlc_shows/film.py, vdlc_shows/episode.py, vdlc_shows/__main__.py, tests/conftest.py, tests/test_report.py, tests/test_settings.py, tests/test_topics.py, tests/test_write.py, tests/test_film.py, tests/test_voice.py, tests/test_book.py, tests/test_episode.py -->
<!-- frozen: tests/test_scripts.py, tests/test_timing.py, tests/test_numbers.py, tests/test_words.py, tests/test_sfx.py, tests/test_aloud.py, tests/test_llm.py, tests/test_mail.py, tests/test_check.py, tests/test_project.py, README.md, .github/workflows/vdlc-github-show.yml -->

**Goal:** `report.say` and `report.output` work, `settings --show` prints environment lines, `write --issue` retries stories 2 and 3, and `episode.said` / `film.loudness` exist and are covered by tests.

**Changes:**
- `vdlc_shows/report.py`: import `os`, `uuid`. Add:
  ```python
  def say(text: str) -> None
  def output(name: str, value: str) -> None
  ```
  `say(text)` prints `text` with `print(text, flush=True)` and, when `GITHUB_STEP_SUMMARY` is set, appends `text.rstrip("\n") + "\n"` to that file. `output(name, value)` returns without writing when `GITHUB_OUTPUT` is unset; when set, appends `name=value\n` for a single-line value, and for a multi-line value appends `name<<__VDLC_OUTPUT_<uuid4().hex>__\n<value>\n__VDLC_OUTPUT_<uuid4().hex>__\n` using the same delimiter on both lines. Keep `Report` and `warning` unchanged.
- `vdlc_shows/settings.py`: add `def variables(show: Show, language: str = "") -> dict[str, str]`. It returns `{"SHOW_NAME": show.name, "SHOW_PREFIX": show.prefix}` plus one entry per name in the existing `VARIABLES` sequence: key `<PREFIX>_<NAME>` with `prefix` upper-cased and `-` replaced by `_`, value `show.env(name)`. Add `<PREFIX>_LANGUAGE` with `language or show.languages[0]`. Do not read or print secrets. If `VARIABLES` is absent, define it from the setting names already accepted by `Show.env` and used by the workflow: `MODEL`, `TEXT_MODEL`, `VOICE`, and `VOICE_<LANG>` for non-main languages.
- `vdlc_shows/topics.py`: add `def run_find(show: Show, out_dir: Path, done: Path) -> dict[str, str]`. It performs the existing find work and returns `{"issue": os.environ.get("ISSUE", ""), "stories": <the topics markdown text>}`. Keep all existing public functions unchanged.
- `vdlc_shows/write.py`: add `def from_issue(show: Show, issue_file: Path, root: Path, made: Path) -> dict`. Read the file with `topics.read_topics(issue_file.read_text(encoding="utf-8"))`. For story numbers `1`, `2`, `3` in order, build the same pick shape documented in the design (`{"episode", "day", "number", "languages", "topic", "note"?}`) using the existing `topics` helpers; call the existing `run(show, pick, root, made)` and return the first made dict. If a story is missing, continue. Catch `ValueError`, `OSError`, and `vdlc_shows.llm.LlmError`; after all three fail, raise `ValueError("stories 1, 2 and 3 failed: <last reason>") from <last error>`. Do not catch `KeyboardInterrupt` or `SystemExit`.
- `vdlc_shows/film.py`: import `re`, `subprocess`, `Path` if not already present. Add:
  ```python
  def loudness(video: Path) -> float | None
  ```
  Run `subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, timeout=60, check=False)`. Parse `mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB` from `stderr`; return the float. Return `None` when ffmpeg is missing, times out, exits non-zero, or the pattern is absent.
- `vdlc_shows/episode.py`: add:
  ```python
  def said(script: dict) -> str
  ```
  Return `"\n".join(line["text"] ...)` for each valid `segment["lines"]` entry whose `"text"` is a string, preserving segment and line order. Ignore malformed entries.
- `vdlc_shows/__main__.py`: add `def _settings(args: argparse.Namespace) -> int` and register `command("settings", _settings, "print the show's variables")`. `_settings` loads the show, calls `settings.variables(show, os.environ.get("LANGUAGE", ""))`, prints one `KEY=value` line per item to stdout, and returns `0`. In `_write`, add `--issue FILE`; when set, call `write.from_issue(show, Path(args.issue), Path(args.root), Path(args.made))` instead of the existing pick path. Add a helper `def _failed(error: Exception) -> int` that calls `report.say(str(error))`, calls `report.output("problem", str(error))`, and returns `1`; wrap each `_find`, `_write`, `_voice`, `_film`, `_book`, `_report`, `_mail` known-failure boundary with it. After successful `_write`, call `report.output("name", made["episode"])`, `report.output("books", json.dumps(made["books"], ensure_ascii=False))`, `report.output("folders", json.dumps([book["folder"] for book in made["books"]], ensure_ascii=False))`, and `report.say` a one-line summary. After successful `_voice`, `_film`, `_book`, call `report.say` with a one-line summary of what was made. In `_find`, call `report.output("issue", result["issue"])` and `report.output("stories", result["stories"])`.
- `tests/conftest.py`: add `GITHUB_OUTPUT` to the `VARIABLES` tuple removed by `_nothing_from_outside`.
- `tests/test_report.py`: add `test_say_prints_and_appends_summary`, `test_say_without_summary`, `test_output_writes_multiline_github_output`, and `test_output_without_github_output_is_noop`. Use `tmp_path`, `monkeypatch.setenv("GITHUB_STEP_SUMMARY", ...)`, `monkeypatch.setenv("GITHUB_OUTPUT", ...)`, `capsys`, and read the files back; `monkeypatch` tears down env automatically.
- `tests/test_settings.py`: add `test_settings_command_prints_show_variables` calling `main(["settings", "--show", str(folder)])` with `monkeypatch.setenv("LANGUAGE", "zh")`; assert exit code `0`, stdout contains `SHOW_NAME=Test Night`, `SHOW_PREFIX=test-night`, and `TEST_NIGHT_LANGUAGE=zh`, and contains no `MAIL_` or `OLLAMA_` value.
- `tests/test_topics.py`: add `test_find_reports_stories_output` using the existing `silent` fixture, a temporary `GITHUB_OUTPUT`, and `main(["find", "--show", str(folder), "--out-dir", str(tmp_path), "--done", str(tmp_path / "done.txt")])`; assert exit code `0`, the output file has a `stories` entry, and its value is the topics markdown.
- `tests/test_write.py`: add `test_write_issue_tries_stories_two_and_three` using the existing `desk` helper so story 1 fails and story 2 passes. Write the issue markdown to `tmp_path / "topics.md"`, call `main(["write", "--show", str(folder), "--issue", str(issue_file), "--root", str(tmp_path), "--made", str(tmp_path / "made.json")])`, and assert exit code `0` and the made episode came from story 2.
- `tests/test_episode.py`: add `test_said_lists_each_line` with a small script dict containing two segments and lines; assert `episode.said(script) == "first\nsecond"`.
- `tests/test_film.py`: add `test_film_loudness_parses_mean_volume` monkeypatching `film.subprocess.run` to return a `subprocess.CompletedProcess` with `stderr="... mean_volume: -23.0 dB"`; assert `film.loudness(Path("x.mp4")) == -23.0`. Add `test_film_loudness_returns_none_when_ffmpeg_fails` monkeypatching `film.subprocess.run` to raise `FileNotFoundError`; assert `None`.
- Update the existing stdout assertions in `tests/test_voice.py::test_the_command_says_what_it_recorded` and `tests/test_book.py::test_the_book_command` to accept the new `report.say` summary lines; do not change their file-writing assertions.

**Definition of done:**
- [ ] `tests/test_report.py`, tests `test_say_prints_and_appends_summary`, `test_say_without_summary`, `test_output_writes_multiline_github_output`, `test_output_without_github_output_is_noop`: prove spec behaviours 15 and 16 with temporary summary/output files and `monkeypatch` teardown.
- [ ] `tests/test_settings.py`, test `test_settings_command_prints_show_variables`: proves spec behaviour 17 by capturing the `settings --show` stdout and checking the exact `SHOW_NAME`, `SHOW_PREFIX`, `<PREFIX>_LANGUAGE`, and absence of secret names.
- [ ] `tests/test_topics.py`, test `test_find_reports_stories_output`: proves spec behaviour 18 for the `stories` output.
- [ ] `tests/test_write.py`, test `test_write_issue_tries_stories_two_and_three`: proves spec behaviour 19 by forcing story 1 to fail and story 2 to pass.
- [ ] `tests/test_episode.py`, test `test_said_lists_each_line`: proves the named `episode.said` engine export.
- [ ] `tests/test_film.py`, tests `test_film_loudness_parses_mean_volume` and `test_film_loudness_returns_none_when_ffmpeg_fails`: prove the named `film.loudness` export and its safe failure path.
- [ ] Updated `tests/test_voice.py` and `tests/test_book.py` command-output tests pass with the new summaries.
- [ ] Observable check: `python -m vdlc_shows settings --show tests/fixtures/show` prints `SHOW_NAME=Test Night`, `SHOW_PREFIX=test-night`, and `TEST_NIGHT_LANGUAGE=en` with no key or mail values.

**Verify:**
```bash
python -m pytest tests/test_report.py tests/test_settings.py tests/test_topics.py tests/test_write.py tests/test_film.py tests/test_voice.py tests/test_book.py tests/test_episode.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: The reusable workflow and composite actions
<!-- phase: 2 -->
<!-- targets: .github/workflows/vdlc-github-show.yml, .github/actions/prepare/action.yml, .github/actions/say-why/action.yml, .github/actionlint.yaml, requirements.in, requirements.txt, tests/actions.py, tests/test_workflow.py -->
<!-- frozen: vdlc_shows/report.py, vdlc_shows/settings.py, vdlc_shows/topics.py, vdlc_shows/write.py, vdlc_shows/film.py, vdlc_shows/episode.py, vdlc_shows/__main__.py, tests/test_report.py, tests/test_settings.py, tests/test_topics.py, tests/test_write.py, tests/test_film.py, tests/test_voice.py, tests/test_book.py, tests/test_episode.py, tests/test_project.py -->

**Goal:** The reusable workflow parses with the exact inputs, secrets, jobs, conditions, matrices, permissions, artifacts, checkouts, and composite actions, and the workflow tests prove it without running GitHub.

**Changes:**
- `requirements.in` and `requirements.txt`: add `pyyaml==6.0.5` exactly.
- `.github/actionlint.yaml`: allow exactly the two unknown job contexts:
  ```yaml
  paths:
    .github/workflows/vdlc-github-show.yml:
      ignore:
        - 'property "workflow_repository" is not defined in object type'
        - 'property "workflow_sha" is not defined in object type'
  ```
- `.github/actions/prepare/action.yml`: composite action with inputs `show` (required string), `language` (default `""`), `ffmpeg` (default `"false"`), `fonts` (default `"false"`); no outputs. Steps:
  - `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0` with `python-version: "3.12"`.
  - `actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0` for pip.
  - `python -m pip install -r "$ENGINE/requirements.txt"` with `ENGINE: ${{ github.action_path }}/../../..`.
  - System packages only when `ffmpeg == 'true'` or `fonts == 'true'`: a `bash` loop `for attempt in 1 2 3`, each attempt running `timeout 300 sudo apt-get update` and `timeout 300 sudo apt-get install -y ...`; build the package list from env (`ffmpeg`, and `fonts-dejavu-core fonts-wqy-zenhei` when fonts requested); after three failed attempts `exit 1`.
  - Run `python -m vdlc_shows settings --show "$SHOW_FOLDER" >> "$GITHUB_ENV"` with `SHOW_FOLDER: ${{ inputs.show }}` and `LANGUAGE: ${{ inputs.language }}`.
- `.github/actions/say-why/action.yml`: composite action with inputs `stage` (required) and `reason` (required), output `problem` from step `why`. The step prints one GitHub warning with `%` replaced by `%25` and newlines replaced by spaces, appends a Markdown section to `GITHUB_STEP_SUMMARY` when set, writes a readable problem file under `$RUNNER_TEMP/vdlc-problem/problem.txt`, and appends a multiline `problem` to `GITHUB_OUTPUT` when set.
- `.github/workflows/vdlc-github-show.yml`: `workflow_call` workflow.
  - Inputs exactly: `show` (string, required), `language` (string, default `""`), `issue` (string, default `""`), `pick` (string, default `"1"`), `note` (string, default `""`).
  - Secrets exactly: `OLLAMA_API_KEY` required; `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER` optional. Do not declare `MAIL_PORT`.
  - Jobs exactly: `find` / `1 · Find the stories`, `write` / `2 · Write the script`, `voice` / `3 · Record the voice`, `film` / `4 · Film the video`, `book` / `5 · Make the script book`, `publish` / `6 · Open the pull request`, `report` / `Report what went wrong`.
  - Every job: check out the caller repo into `.` with `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`; check out the engine with `repository: ${{ job.workflow_repository }}`, `ref: ${{ job.workflow_sha }}`, `path: .vdlc-engine`; run `uses: ./.vdlc-engine/.github/actions/prepare` with `show`, `language`, and job-specific `ffmpeg`/`fonts`; run `uses: ./.vdlc-engine/.github/actions/say-why` on failure/cancellation with the job display name as `stage` and the engine `problem` output or a generic reason.
  - `find`: `if: ${{ github.event_name != 'issue_comment' && inputs.issue == '' }}`; permissions `contents: read`, `issues: write`, `pull-requests: read`; outputs `issue` and `stories`; run the existing `python -m vdlc_shows find --show "$SHOW" --out-dir .vdlc-out --done pull-requests.txt`; create/update the issue with `gh issue create`/`gh issue comment` and close older labelled issues, then write `issue` and `stories` to `GITHUB_OUTPUT`; upload `work-write`? Do not upload here; the find job passes markdown in the `stories` output.
  - `write`: `needs: [find]`; `if: ${{ always() && (github.event_name == 'issue_comment' || inputs.issue != '' || (needs.find.result == 'success' && needs.find.outputs.stories != '')) }}`; permissions `contents: read`, `issues: write`; outputs `name`, `books`, `folders`; for a day run write the `stories` markdown to `.vdlc-out/topics.md` and run `write --issue .vdlc-out/topics.md`; for a pick keep the existing `--pick` path unchanged and add no new CLI flags; upload `work-write` containing `.vdlc-out` and the show’s `episodes/` with `retention-days: 1` and `overwrite: true`.
  - `voice`: `needs: [write]`; matrix `book: ${{ fromJSON(needs.write.outputs.books) }}` with `fail-fast: false`; name `3 · Record the voice (${{ matrix.book.language }})`; permissions `contents: read`; download `work-write`; run `python -m vdlc_shows voice --show "$SHOW" --episode "${{ matrix.book.folder }}"`; upload `work-voice-${{ matrix.book.language }}` with `retention-days: 1` and `overwrite: true`.
  - `film`: `needs: [write, voice]`; matrix same; name `4 · Film the video (${{ matrix.book.language }})`; permissions `contents: read`; download `work-write`; download `work-voice-${{ matrix.book.language }}` with `continue-on-error: true`; a first step sets `ready=true` only when the voice artifact exists; film steps run only when `steps.ready.outputs.ready == 'true'`; run `python -m vdlc_shows film --show "$SHOW" --episode "${{ matrix.book.folder }}"`; upload `<prefix>-<episode>-video-<language>` with `retention-days: 30`.
  - `book`: `needs: [write, voice]`; matrix same; name `5 · Make the script book (${{ matrix.book.language }})`; permissions `contents: read`; download `work-write`; download `work-voice-${{ matrix.book.language }}` with `continue-on-error: true`; always run `python -m vdlc_shows book --show "$SHOW" --episode "${{ matrix.book.folder }}"` after the optional download; upload `<prefix>-<episode>-book-<language>` with `retention-days: 30`.
  - `publish`: `needs: [write, voice, film, book]`; `if: ${{ always() && needs.write.result == 'success' && needs.write.outputs.name != '' }}`; permissions `contents: write`, `issues: write`, `pull-requests: write`; download all artifacts with `pattern: '*'`, `merge-multiple: true`, `path: .vdlc-artifacts`; create branch `${SHOW_PREFIX}/${NAME}-${GITHUB_RUN_NUMBER}.${GITHUB_RUN_ATTEMPT}`; stage with `git add -A`, then `git reset -- '*.wav' '*.mp4'`; commit; push; run `gh pr create`; on refusal write the compare link `https://github.com/${GITHUB_REPOSITORY}/compare/${BASE}...${BRANCH}?expand=1`; run the existing `python -m vdlc_shows report` to write the page and issue body, comment the issue, and run the existing `python -m vdlc_shows mail` with book PDFs first, videos after, and no failure when mail is missing or wrong.
  - `report`: `needs: [find, write, voice, film, book, publish]`; `if: ${{ always() && (contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')) }}`; permissions `contents: read`, `issues: write`; download `work-problem-*` with `continue-on-error: true`; append each `stage: reason` to `GITHUB_STEP_SUMMARY` and comment on `needs.find.outputs.issue || inputs.issue` with `gh issue comment`; if no issue number, keep the report on the page.
- `tests/actions.py`: small PyYAML helpers:
  ```python
  def load(path: Path) -> dict
  def job(workflow: dict, name: str) -> dict
  def steps(job: dict) -> list[dict]
  def uploads(workflow: dict) -> list[tuple[str, dict]]
  def checkout_steps(job: dict) -> list[dict]
  def uses_steps(job: dict) -> list[str]
  ```
  Also `def expression_text(value: object) -> str` to flatten GitHub expression strings and `def permission(job: dict, name: str) -> str | None`.
- `tests/test_workflow.py`: add tests `test_the_call_inputs_and_secrets`, `test_the_jobs_have_the_exact_ids_and_names`, `test_find_is_skipped_for_a_comment_or_issue`, `test_write_runs_after_find_or_alone_for_a_pick`, `test_voice_film_and_book_matrix_uses_books`, `test_film_and_book_dependencies_and_book_without_voice`, `test_work_artifacts_are_one_day_and_overwrite`, `test_video_and_book_artifacts_last_thirty_days`, `test_every_job_checks_out_engine_and_uses_composite_actions`, `test_only_publish_has_contents_write`, `test_prepare_retries_packages_three_times_with_a_timeout`, `test_prepare_writes_settings_to_github_env`, `test_say_why_writes_summary_and_output`, `test_actionlint_allows_only_the_two_job_contexts`, `test_publish_branch_excludes_wav_and_mp4_and_reports`, `test_report_runs_on_failure_or_cancellation`. Tests read YAML and action YAML only; no network, no running GitHub.

**Definition of done:**
- [ ] `tests/test_workflow.py`, tests `test_the_call_inputs_and_secrets` and `test_the_jobs_have_the_exact_ids_and_names`: prove spec behaviours 1, 2, 3.
- [ ] `tests/test_workflow.py`, tests `test_find_is_skipped_for_a_comment_or_issue`, `test_write_runs_after_find_or_alone_for_a_pick`, `test_voice_film_and_book_matrix_uses_books`, `test_film_and_book_dependencies_and_book_without_voice`: prove spec behaviours 4–8 and 21.
- [ ] `tests/test_workflow.py`, tests `test_work_artifacts_are_one_day_and_overwrite`, `test_video_and_book_artifacts_last_thirty_days`: prove spec behaviours 9 and 10.
- [ ] `tests/test_workflow.py`, tests `test_every_job_checks_out_engine_and_uses_composite_actions`, `test_only_publish_has_contents_write`, `test_prepare_retries_packages_three_times_with_a_timeout`, `test_prepare_writes_settings_to_github_env`, `test_say_why_writes_summary_and_output`: prove spec behaviours 11–14.
- [ ] `tests/test_workflow.py`, test `test_actionlint_allows_only_the_two_job_contexts`: proves spec behaviour 27.
- [ ] `tests/test_workflow.py`, test `test_publish_branch_excludes_wav_and_mp4_and_reports`: proves spec behaviours 22 and 23 at YAML level.
- [ ] `tests/test_workflow.py`, test `test_report_runs_on_failure_or_cancellation`: proves spec behaviour 24 at YAML level.
- [ ] Observable check: `python - <<'PY'` is not used; `python -m pytest tests/test_workflow.py -v` reads the workflow and actions directly.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Rehearse whole runs
<!-- phase: 3 -->
<!-- targets: tests/stand_in.py, tests/stand_in_gh.py, tests/test_rehearsal.py -->
<!-- frozen: .github/workflows/vdlc-github-show.yml, .github/actions/prepare/action.yml, .github/actions/say-why/action.yml, .github/actionlint.yaml, vdlc_shows/**, tests/test_workflow.py, tests/actions.py, tests/test_report.py, tests/test_settings.py, tests/test_topics.py, tests/test_write.py, tests/test_film.py, tests/test_voice.py, tests/test_book.py, tests/test_episode.py, tests/test_project.py, README.md -->

**Goal:** Offline rehearsals run the workflow shell with real git, real `jq`, and a stand-in `gh`, proving the ordered handoff, failure report, refused-PR compare link, and missing-mail continuation.

**Changes:**
- `tests/stand_in.py`: provide:
  ```python
  @dataclass
  class Run:
      root: Path
      workflow: dict
      inputs: dict[str, str]
      secrets: dict[str, str]
      event: dict[str, object]
      outputs: dict[str, dict[str, str]]
      artifacts: dict[str, Path]
      problems: list[tuple[str, str]]

  def load_workflow(path: Path) -> dict
  def evaluate_if(expression: str, context: dict[str, object]) -> bool
  def run_job(run: Run, job_id: str) -> str
  def run_workflow(run: Run, order: list[str]) -> dict[str, str]
  ```
  `run_job` executes `run` steps with `subprocess.run(["bash", "-e", "-o", "pipefail", "-c", command], cwd=run.root, env=env, text=True)` using per-step `GITHUB_OUTPUT`, `GITHUB_STEP_SUMMARY`, and `GITHUB_ENV` files. It copies the engine into `run.root/.vdlc-engine` and fakes checkout/upload/download artifact steps into `run.artifacts`. It evaluates the documented conditions for `github.event_name`, `inputs.*`, `needs.*.result`, `always()`, `failure()`, `cancelled()`, `contains`, and `fromJSON`. It records each failed `say-why` stage/reason into `run.problems`.
- `tests/stand_in_gh.py`: executable Python `gh` stand-in. It reads `GH_LOG` (JSON lines) and optional `GH_PR_REFUSED=1`. `gh issue create` prints a fake issue URL and writes the number to `GH_ISSUE_FILE`. `gh issue comment` appends `{"issue": ..., "body": ...}` to `GH_LOG`. `gh pr create` exits `1` with a message when `GH_PR_REFUSED` is set, otherwise prints a fake pull request URL. `gh api` returns an empty JSON object. Tests install it at `tmp_path / "bin" / "gh"` with mode `0o755` and prepend it to `PATH`.
- `tests/test_rehearsal.py`: fixtures `studio` (a temp git repo with a `shows/test-night` copy of `tests/fixtures/show`, `git init`, `git config user.email/name`, initial commit) and `actions` (a `Run` built from `.github/workflows/vdlc-github-show.yml`). Add tests:
  - `test_comment_pick_skips_find_and_publishes`: event `issue_comment`, inputs `show=shows/test-night`, `issue=7`, `pick=2`, `note=try this`; run `find`, `write`, `voice`, `film`, `book`, `publish`; assert `find` is skipped, `publish` runs, the branch matches `test-night/<episode>-<run>.<attempt>`, `git show --name-only` includes script/book files and excludes `*.wav` and `*.mp4`, and the fake `gh` log shows an issue comment.
  - `test_failed_voice_still_books_and_reports`: make the `voice` step exit `1` for `zh`; run `voice`, `film`, `book`, `report`; assert `book` still made the Chinese book, `film` did not run for Chinese, and `report` appended `3 · Record the voice (zh): ...` to `GITHUB_STEP_SUMMARY` and to the fake issue comment.
  - `test_refused_pull_request_gives_compare_link`: set `GH_PR_REFUSED=1`; run `publish`; assert exit `0`, and the summary and fake issue comment contain `https://github.com/<owner>/<repo>/compare/`.
  - `test_missing_mail_continues`: leave mail secrets empty; run `publish`; assert exit `0`, the email step records a mail problem, and the pull request still happens.
  - `test_work_problem_artifacts_are_one_day_and_overwrite`: assert every `work-problem-*` upload uses `retention-days: 1` and `overwrite: true`.
- Use `git` and `jq` from the runner: write outputs as JSON where needed and parse with `subprocess.run(["jq", "-r", ...], text=True, check=True)`. No network, no real GitHub, no real mail.

**Definition of done:**
- [ ] `tests/test_rehearsal.py`, test `test_comment_pick_skips_find_and_publishes`: proves the comment/pick path and publish branch/commit behaviour from spec behaviours 5, 21, 22.
- [ ] `tests/test_rehearsal.py`, test `test_failed_voice_still_books_and_reports`: proves the per-language book-without-voice and report stage/reason behaviour from spec behaviours 8 and 24.
- [ ] `tests/test_rehearsal.py`, test `test_refused_pull_request_gives_compare_link`: proves spec behaviour 23.
- [ ] `tests/test_rehearsal.py`, test `test_missing_mail_continues`: proves spec behaviour 25.
- [ ] `tests/test_rehearsal.py`, test `test_work_problem_artifacts_are_one_day_and_overwrite`: proves the failure-artifact half of spec behaviour 9.
- [ ] Fixtures tear down the temp git repo and fake `gh` path by using only `tmp_path` and `monkeypatch`; no background process remains.

**Verify:**
```bash
python -m pytest tests/test_rehearsal.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Show template and README
<!-- phase: 4 -->
<!-- targets: templates/show.yml, tests/test_template.py, tests/test_project.py, README.md -->
<!-- frozen: .github/workflows/vdlc-github-show.yml, .github/actions/prepare/action.yml, .github/actions/say-why/action.yml, .github/actionlint.yaml, vdlc_shows/**, tests/test_workflow.py, tests/actions.py, tests/stand_in.py, tests/stand_in_gh.py, tests/test_rehearsal.py, tests/test_report.py, tests/test_settings.py, tests/test_topics.py, tests/test_write.py, tests/test_film.py, tests/test_voice.py, tests/test_book.py, tests/test_episode.py -->

**Goal:** `templates/show.yml` owns the show triggers, permissions, named secrets, full engine commit and call wiring, and the README documents the staged workflow and new commands.

**Changes:**
- `templates/show.yml`: add a show-owned wrapper with no real show name. Use the generic placeholder `my-show` and `shows/my-show`.
  - Triggers: `schedule` with one cron hour placeholder, `workflow_dispatch` with inputs `language`, `issue`, `pick` (default `"1"`), `note`, and `issue_comment` on `created`.
  - `concurrency`: `group: vdlc-show-${{ github.repository }}`, `cancel-in-progress: false`.
  - `permissions`: `contents: write`, `issues: write`, `pull-requests: write`.
  - Job `allow`: runs on `ubuntu-latest`; `if` allows `workflow_dispatch` and `schedule`, and for `issue_comment` requires `github.event.comment.author_association` in `OWNER`, `MEMBER`, `COLLABORATOR`, `contains(github.event.issue.labels.*.name, 'my-show-topics')`, and `startsWith(github.event.comment.body, '/pick ')`. It parses `/pick <number>` and optional text into step outputs `ok`, `issue`, `pick`, `note`.
  - Job `show`: `needs: allow`, `if: ${{ needs.allow.outputs.ok == 'true' }}`, `uses: ly2xxx/vdlc-shows/.github/workflows/vdlc-github-show.yml@<FULL_ENGINE_SHA>` where `<FULL_ENGINE_SHA>` is the literal 40-character lower-case hex commit of the engine being built; with `show: shows/my-show`, `language`, `issue`, `pick`, and `note` from `needs.allow.outputs` or trigger defaults; secrets by name for `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`.
  - Include comments that the show replaces `my-show`, the cron hour, the topics label and the engine SHA when copying the template.
- `tests/test_template.py`: add tests `test_template_has_the_show_owned_triggers_and_permissions`, `test_template_allows_owner_member_collaborator_and_pick_on_labelled_issue`, `test_template_passes_the_named_secrets_and_full_engine_commit`. Parse with `tests.actions.load`; assert the schedule, dispatch inputs, issue_comment trigger, concurrency, permissions, `author_association`, label, `/pick`, explicit secret names, `uses` ending in a 40-character `[0-9a-f]{40}` SHA, and `with.show` containing `shows/my-show`.
- `tests/test_project.py`: extend `test_the_readme_names_every_command_setting_and_file` to require `settings`, `write --issue`, `prepare`, `say-why`, `vdlc-github-show.yml`, `templates/show.yml`, `report.say`, `report.output`, `episode.said`, and `film.loudness` in `README.md`. Keep `test_the_engine_names_no_show` passing by using only `my-show` / `Test Night` in fixtures and tests, not in `vdlc_shows/`, `.github/`, or `templates/`.
- `README.md`: add a “Staged workflow” section with the reusable workflow path, the ordered jobs, the artifacts and retention rules, the two composite actions, `settings --show`, `write --issue`, and the template copy/edit steps. Add `settings` to the command list and extend the `write` description with `--issue`.

**Definition of done:**
- [ ] `tests/test_template.py`, test `test_template_has_the_show_owned_triggers_and_permissions`: proves spec behaviours 26 and the schedule/form/comment/concurrency/permissions half of the intent.
- [ ] `tests/test_template.py`, test `test_template_allows_owner_member_collaborator_and_pick_on_labelled_issue`: proves the “who may pick” and `/pick` rule.
- [ ] `tests/test_template.py`, test `test_template_passes_the_named_secrets_and_full_engine_commit`: proves the named secrets and full engine commit.
- [ ] `tests/test_project.py`, updated `test_the_readme_names_every_command_setting_and_file`: proves the README documents the staged workflow and new engine interfaces.
- [ ] Observable check: `python -m pytest tests/test_template.py tests/test_project.py -v` passes with no network.

**Verify:**
```bash
python -m pytest tests/test_template.py tests/test_project.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Workflow condition expressions can be skipped by GitHub when a previous job is skipped. Phase 2’s `always()` assertions and Phase 3’s comment-pick rehearsal catch this.
- Matrix jobs overwrite each other’s outputs. The plan avoids relying on matrix job outputs and uses per-language artifacts; Phase 2 checks names/retention, Phase 3 checks per-language film/book behaviour.
- `download-artifact` with `pattern` finds nothing without failing, while `name` fails. Phase 2 tests inspect the pattern/name choice; Phase 3 exercises missing voice artifacts.
- `git add` with exclude patterns can silently miss new folders. Phase 2 checks the `git add -A` + `git reset -- '*.wav' '*.mp4'` sequence, and Phase 3 checks the committed file list.
- The template’s literal engine SHA is not known at plan time. Phase 4 tests assert the shape and Phase 4’s open question records the assumption.
- Missing mail secrets must never stop a run. Phase 3’s `test_missing_mail_continues` proves it.

## Open questions
- The composite action input/output names and the `prepare` timeout are not shown in the facts. This plan fixes `prepare` inputs as `show`, `language`, `ffmpeg`, `fonts`, no outputs, and a 300-second timeout per system-package attempt; `say-why` inputs are `stage`, `reason`, output `problem`.
- `episode.said` and `film.loudness` have no signatures in the facts. This plan fixes `said(script: dict) -> str` and `loudness(video: Path) -> float | None`; if an existing caller requires another signature, keep the public name and adjust only the call site.
- `write --issue FILE` has no internal signature in the facts. This plan adds `write.from_issue(show, issue_file, root, made)` and keeps the CLI option as the public interface; the existing pick path is unchanged.
- The exact shape of the `find` job’s `issue` output is not shown. Assumption: `stories` is the topics Markdown and `issue` is the issue number written by the workflow’s `gh issue create` step; the engine command writes `stories` and an `ISSUE`-derived `issue` when that variable is set.
- `MAIL_PORT` is used by `mail.py` but is not in the piece 5 `workflow_call` secrets list. Assumption: this workflow does not declare it.
- `templates/show.yml` call wiring is not shown. Assumption: the template parses `/pick`, passes the documented string inputs, passes secrets by name, and pins the engine at a literal 40-hex SHA. The engine repository path is assumed `ly2xxx/vdlc-shows`.
- Exact work-artifact suffixes beyond `work-` and exact book suffixes beyond `<prefix>-<episode>-book-` are not shown. Tests match the stated prefixes and retention only.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/005-vdlc-shows-piece-5-the-staged/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/005-vdlc-shows-piece-5-the-staged`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

