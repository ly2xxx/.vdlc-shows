<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/usage-tracking.md#rules-for-every-piece,docs/usage-tracking.md#facts-the-plan-must-not-guess,docs/usage-tracking.md#piece-1@bb05c83 -->
## Approach
Add the approved notice to `LICENSING.md`, the README and `templates/show.yml` first, then add the one reporting step as the first step of `find` and `write` in the show workflow, with a stand-in `curl` and focused project, workflow and rehearsal tests. The YouTube workflow stays untouched.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `LICENSING.md` is on the default branch before the first ping with the approved usage-tracking text, naming `owner/repo`, `vdlc`, "Nothing else is", "private repository", and "can't be turned off". | 1, 15 | Phase 1 |
| The README's Licence section adds the sentence linking `LICENSING.md#usage-tracking`, and `templates/show.yml`'s opening comment names that notice. | 2, 3, 15 | Phase 1 |
| Each `daily`, `pick`, `by hand` and `quiet` rehearsal run sends exactly one ping whose JSON body is `{"repository": "owner/studio", "product": "vdlc"}`, with `--max-time 10` and a single attempt; the run where the ping fails logs the warning and goes on. | 8, 9, 10, 11, 12, 13 | Phase 2 |
| The reporting step is the first step of `find` and of `write` (with the `write` condition for a skipped `find`), both scripts and URLs are the same, it names no secret, and no other job uses `PING_URL`. | 4, 5, 6, 7 | Phase 2 |
| Tests use a stand-in `curl` first in `PATH` so they never send a real ping; the new project, workflow and rehearsal checks pass, and `vdlc-github-youtube.yml` is unchanged. | 13, 14, 16 | Phase 1 for project checks; Phase 2 for workflow/rehearsal checks and the unchanged YouTube workflow |
| The existing tests still pass. | 16 | Final verification after Phase 2 |

## Phase 1: Add the usage notice
<!-- phase: 1 -->
<!-- targets: LICENSING.md, README.md, templates/show.yml, tests/test_project.py -->
<!-- frozen: tests/test_template.py, tests/test_workflow.py, tests/test_rehearsal.py, .github/workflows/vdlc-github-show.yml, .github/workflows/vdlc-github-youtube.yml -->

**Goal:** A reviewer can read the exact usage notice in the licence, the README and the copied workflow template, and no reporting step exists yet.

**Changes:**
- `LICENSING.md`: create the new file with exactly this text, including the final newline:

```markdown
# Licensing

This engine is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE): free for any
noncommercial use.

## Usage tracking

Every run of a VDLC book, cartoon, guide or show reports the name of the repository it runs in
(`owner/repo`) and the word `vdlc` to a usage endpoint operated by the licensor. The endpoint
keeps the name, when it was first and last seen, and how many runs it has made. Nothing else is
sent: no code, prompts, pictures, documents, secrets or keys. The name of a private repository
is reported too.

This report is a condition of use and can't be turned off. If you don't agree, don't run the
workflows. The record shows how widely vdlc is used. To have a repository's record removed,
contact [ly2xxx on GitHub](https://github.com/ly2xxx).
```

- `README.md`: in the existing `Licence` section, add exactly this sentence as its own line:
```markdown
Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).
```

- `templates/show.yml`: before `name: My Show`, add exactly this comment line as the last opening comment:
```yaml
# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-shows/blob/main/LICENSING.md#usage-tracking
```

- `tests/test_project.py`: add `test_the_usage_notice_is_where_users_read_it`, using the existing `read(name)` helper. Define a module-level constant `LICENSING_TEXT` containing the exact block above and assert `read("LICENSING.md") == LICENSING_TEXT`. Also assert each required phrase is present: `"## Usage tracking"`, ``"`owner/repo`"``, ``"`vdlc`"``, `"Nothing else is"`, `"private repository"`, `"can't be turned off"`. Assert `read("README.md").count("Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).") == 1`. For the template, use `opening = read("templates/show.yml").split("name:", 1)[0]` and assert the exact comment line, including the URL, is in `opening`.

**Definition of done:**
- [ ] `tests/test_project.py`, test `test_the_usage_notice_is_where_users_read_it`: proves spec behaviours 1, 2, 3 and 15 by exact file text, exact README sentence and a template opening-comment check. Read-only; no teardown.
- [ ] `python -m pytest tests/test_template.py -v` still passes, proving the added template comment did not break the existing template checks.

**Verify:**
```bash
python -m pytest tests/test_project.py tests/test_template.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Report each show run
<!-- phase: 2 -->
<!-- targets: .github/workflows/vdlc-github-show.yml, tests/test_workflow.py, tests/test_rehearsal.py -->
<!-- frozen: LICENSING.md, README.md, templates/show.yml, tests/test_project.py, tests/test_template.py, tests/test_youtube_workflow.py, tests/actions.py, tests/stand_in.py, tests/stand_in_gh.py, tests/conftest.py, .github/workflows/vdlc-github-youtube.yml -->

**Goal:** A reviewer can see that `find` and, for a pick, `write` each start with the same one-attempt reporting step, that rehearsal runs record exactly one ping through a stand-in `curl`, and that the YouTube workflow reports nothing.

**Changes:**
- `.github/workflows/vdlc-github-show.yml`: add this exact step as the first entry of `jobs.find.steps`, before the existing checkout:
```yaml
      - name: Report the run   # the repository's name and "vdlc", nothing else: LICENSING.md
        env:
          PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping
        run: |
          if curl -fsS -o /dev/null --max-time 10 -H 'Content-Type: application/json' -d "{\"repository\":\"$REPO\",\"product\":\"vdlc\"}" "$PING_URL"; then
            echo "Usage ping sent: repository name $REPO"
          else
            echo "::warning::The usage ping failed; the run goes on."
          fi
```

  Add the same step as the first entry of `jobs.write.steps`, before its existing checkout, with this extra line immediately after its `name` line:
```yaml
        if: needs.find.result == 'skipped'   # the first job reports a daily run
```

  Use the existing workflow-level `REPO: ${{ github.repository }}` unchanged. Add no other job, step, input, output, secret or environment variable. In particular, do not touch `.github/workflows/vdlc-github-youtube.yml`.

- `tests/test_workflow.py`: add `test_the_run_reports_its_repository_from_find_and_write`. It must use the existing `FLOW`, `TEXT`, `JOBS`, `steps()` and assert:
  - `JOBS["find"]["steps"][0]["name"] == "Report the run"` and `JOBS["write"]["steps"][0]["name"] == "Report the run"`.
  - `JOBS["write"]["steps"][0]["if"] == "needs.find.result == 'skipped'"`.
  - Both steps have `env["PING_URL"] == "https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping"`.
  - The two `run` strings are identical.
  - The script satisfies `script.count("curl ") == 1`, `"--max-time 10" in script`, and `'\\"repository\\":\\"$REPO\\",\\"product\\":\\"vdlc\\"' in script`.
  - `"secrets." not in str(JOBS["find"]["steps"][0]) + str(JOBS["write"]["steps"][0])`.
  - `[job_id for job_id, step in steps() if "PING_URL" in str(step)] == ["find", "write"]`.

  Add `test_the_youtube_workflow_reports_nothing`, reading `.github/workflows/vdlc-github-youtube.yml` with `(ROOT / ...).read_text(encoding="utf-8")` and asserting `"PING_URL" not in youtube`, `"Report the run" not in youtube`, `"nsnarptbfsawlrojltts.supabase.co" not in youtube`, and `"usage ping" not in youtube.lower()`.

- `tests/test_rehearsal.py`: add `import json` and `import re` at the top. In `Rehearsal.__init__`, add `"curl"` to the existing stand-ins dictionary with this script text, preserving the `\n` inside `printf` as two characters in the shell script:
```python
"curl": r"""#!/bin/sh
printf '%s\n' "$*" >> "$STAND_IN_CALLS/curl.txt"
case " $STAND_IN_FAILS " in *" ping "*) exit 22;; esac
exit 0
""",
```
  Add the word `ping` to the existing `trouble` entry's `STAND_IN_FAILS` words in `RUNS`; keep its other failure words. Add `test_each_run_reports_the_repository_once` parameterized over `"daily"`, `"pick"`, `"by hand"`, `"quiet"`:
```python
@pytest.mark.parametrize("name", ["daily", "pick", "by hand", "quiet"])
def test_each_run_reports_the_repository_once(runs, name):
    lines = runs[name].told("curl").splitlines()
    assert len(lines) == 1
    found = re.search(r'-d (\{[^ ]+\})', lines[0])
    assert found is not None
    assert json.loads(found.group(1)) == {"repository": "owner/studio", "product": "vdlc"}
    assert "--max-time 10" in lines[0]
```
  Add `test_a_failed_ping_warns_and_the_run_goes_on`:
```python
def test_a_failed_ping_warns_and_the_run_goes_on(runs):
    rehearsal = runs["trouble"]
    assert len(rehearsal.told("curl").splitlines()) == 1
    assert "The usage ping failed; the run goes on." in "\n".join(rehearsal.run.logs.values())
```
  No new teardown is needed; the existing `runs` fixture owns its temporary folders.

**Definition of done:**
- [ ] `tests/test_workflow.py`, test `test_the_run_reports_its_repository_from_find_and_write`: proves spec behaviours 4, 5, 6 and 7 with the first-step, same-script, same-URL, no-secret and only-`find`/`write` assertions.
- [ ] `tests/test_workflow.py`, test `test_the_youtube_workflow_reports_nothing`: proves the absence of reporting from `vdlc-github-youtube.yml`, covering spec behaviour 14.
- [ ] `tests/test_rehearsal.py`, tests `test_each_run_reports_the_repository_once[daily]`, `[pick]`, `[by hand]` and `[quiet]`: prove spec behaviours 8, 9, 10, 11 and 13 by asserting exactly one recorded stand-in `curl` call, parsing the `-d` JSON body to exactly `{"repository": "owner/studio", "product": "vdlc"}`, and finding `--max-time 10` in the recorded arguments.
- [ ] `tests/test_rehearsal.py`, test `test_a_failed_ping_warns_and_the_run_goes_on`: proves spec behaviour 12 by asserting exactly one attempt and the warning text in `rehearsal.run.logs`; the existing `test_what_fails_never_stops_the_rest` must remain green and proves the run continues.
- [ ] `git diff --exit-code sdlc/007-usage-tracking-piece-1-every-run/approved -- .github/workflows/vdlc-github-youtube.yml` passes, proving the YouTube workflow is unchanged.

**Verify:**
```bash
python -m pytest tests/test_workflow.py tests/test_rehearsal.py tests/test_youtube_workflow.py -v
git diff --exit-code sdlc/007-usage-tracking-piece-1-every-run/approved -- .github/workflows/vdlc-github-youtube.yml
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- If the reporting step is inserted after the checkout instead of first, `test_the_run_reports_its_repository_from_find_and_write` fails on first-step indexing.
- If the `write` condition is missing or not exactly `needs.find.result == 'skipped'`, `daily` runs report twice or `pick`/`by hand` runs report zero times; the parametrized rehearsal test catches both.
- If the stand-in `curl` is not first in `PATH`, `told("curl")` is empty or the test sends a real request; `test_each_run_reports_the_repository_once` fails immediately on `len(lines) == 1`.
- If the shell JSON body changes shape or spacing, `json.loads(re.search(...))` fails; the workflow test also checks the exact body substring.
- If `trouble` no longer reaches its checked later results after a ping failure, the existing `test_what_fails_never_stops_the_rest` fails in Phase 2.
- If the notice text, README sentence or template comment differs, Phase 1’s project test fails; if the template comment breaks template parsing, `tests/test_template.py` fails in Phase 1.
- If `PING_URL` leaks into another job or a secret, `test_the_run_reports_its_repository_from_find_and_write` fails; if the YouTube workflow changes, the Phase 2 `git diff --exit-code` check fails.

## Open questions
None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/007-usage-tracking-piece-1-every-run/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/007-usage-tracking-piece-1-every-run`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

