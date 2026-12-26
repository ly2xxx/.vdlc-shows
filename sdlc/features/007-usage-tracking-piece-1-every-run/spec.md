<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/usage-tracking.md#rules-for-every-piece,docs/usage-tracking.md#facts-the-plan-must-not-guess,docs/usage-tracking.md#piece-1@1a8d616 -->
## Summary
The show workflow gains a single usage-reporting step that sends only the repository name and `vdlc` to the licensor’s endpoint, with a user-facing notice in `LICENSING.md`, the README and the copied workflow template. Users and the licensor can see what is reported, while a failed report logs a warning and never stops a run.

## Behaviour
1. Given the repository at the change under test, when `LICENSING.md` is read from the repository root, then it exists and matches the approved licensing text in Interfaces, including `owner/repo`, `vdlc`, “Nothing else is”, “private repository”, and “can't be turned off”.
2. Given `README.md`, when its existing “Licence” section is read, then it contains exactly `Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).`
3. Given `templates/show.yml`, when the opening comments before `name:` are read, then they include exactly `# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-shows/blob/main/LICENSING.md#usage-tracking`.
4. Given `.github/workflows/vdlc-github-show.yml`, when the first step of job `find` is read, then it is named `Report the run`, uses `PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping`, and runs one `curl` attempt with `--max-time 10` that posts only the repository and `vdlc` and names no secret.
5. Given `.github/workflows/vdlc-github-show.yml`, when the first step of job `write` is read, then it is the same step as in `find` with the same script and `PING_URL`, plus `if: needs.find.result == 'skipped'`.
6. Given `.github/workflows/vdlc-github-show.yml`, when the `Report the run` steps in `find` and `write` are compared, then their `run` scripts are identical, their `PING_URL` values are identical, and neither contains `secrets.`.
7. Given `.github/workflows/vdlc-github-show.yml`, when all jobs and steps are searched for `PING_URL`, then only the `Report the run` steps in `find` and `write` use it.
8. Given a `daily` rehearsal run, when it runs with the stand-in `curl` first in `PATH`, then exactly one ping is recorded, its JSON body equals `{"repository": "owner/studio", "product": "vdlc"}`, and its arguments include `--max-time 10`.
9. Given a `pick` rehearsal run, when it runs with the stand-in `curl` first in `PATH`, then exactly one ping is recorded, its JSON body equals `{"repository": "owner/studio", "product": "vdlc"}`, and its arguments include `--max-time 10`.
10. Given a `by hand` rehearsal run, when it runs with the stand-in `curl` first in `PATH`, then exactly one ping is recorded, its JSON body equals `{"repository": "owner/studio", "product": "vdlc"}`, and its arguments include `--max-time 10`.
11. Given a `quiet` rehearsal run, when it runs with the stand-in `curl` first in `PATH`, then exactly one ping is recorded, its JSON body equals `{"repository": "owner/studio", "product": "vdlc"}`, and its arguments include `--max-time 10`.
12. Given the `trouble` rehearsal run with `STAND_IN_FAILS` containing `ping`, when the reporting step runs, then exactly one ping attempt is recorded, the log contains `The usage ping failed; the run goes on.`, and the run continues to its already-checked results.
13. Given any rehearsal run that reaches the reporting step, when tests inspect `curl.txt`, then the stand-in `curl` recorded the call and no real network request was sent.
14. Given the change under test, when its changed files and `.github/workflows/vdlc-github-youtube.yml` are inspected, then that workflow file is unchanged and contains no `PING_URL`, no `Report the run` step, and no usage-ping call.
15. Given the change under test, when the repository contents are checked, then `LICENSING.md`, the README sentence, the template comment and the reporting step are present together at the same commit.
16. Given the full test suite, when it is run without network access, secrets or manual steps, then all existing tests and the new `tests/test_project.py`, `tests/test_workflow.py` and `tests/test_rehearsal.py` checks pass.

## Interfaces
No Python function, class, parameter, return type, CLI command, route, or JSON response shape is added or changed.

### `.github/workflows/vdlc-github-show.yml`
Add this step as the first step of job `find`:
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
Add the same step as the first step of job `write`, with this line after its `name`:
```yaml
  if: needs.find.result == 'skipped'   # the first job reports a daily run
```
The existing workflow-level `REPO: ${{ github.repository }}` is used unchanged. No other job, step, input, output, secret, or environment variable is added or changed.

### `LICENSING.md`
New file with exactly this text:
````markdown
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
````

### `README.md`
In the existing `Licence` section, add exactly:
```markdown
Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).
```

### `templates/show.yml`
Before `name:`, add exactly:
```yaml
# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-shows/blob/main/LICENSING.md#usage-tracking
```

### `tests/test_rehearsal.py`
Extend the stand-ins dictionary written in `Rehearsal.__init__` with a `curl` entry whose script writes its arguments as a line to `curl.txt` and exits with 22 when `STAND_IN_FAILS` contains `ping`. Add checks that `daily`, `pick`, `by hand` and `quiet` each send exactly one ping recorded through `Rehearsal.told("curl")`, with the body parsed as JSON equal to `{"repository": "owner/studio", "product": "vdlc"}` and arguments containing `--max-time 10`; and that the `trouble` run with `STAND_IN_FAILS` containing `ping` logs `The usage ping failed; the run goes on.` and continues.

### `tests/test_workflow.py`
Add checks using the existing `FLOW`, `TEXT`, `JOBS` and `steps()` that `Report the run` is the first step of `find` and of `write`, that both scripts and `PING_URL` values are identical, that the step names no secret, and that no step outside `find` and `write` uses `PING_URL`.

### `tests/test_project.py`
Add checks using the existing `read(name)` that `LICENSING.md` contains “Usage tracking”, `owner/repo`, `vdlc`, “Nothing else is”, “private repository” and “can't be turned off”; that `README.md` links `LICENSING.md#usage-tracking`; and that the `templates/show.yml` opening comment names that notice.

## Out of scope
No switch, setting, input or opt-out to turn reporting off.
No retries, backoff, timed repeats, or multiple ping attempts.
No counting or reporting each workflow, job or stage separately.
No endpoint implementation, schema, backend, response handling, or record-removal automation.
No data beyond the repository name and product value `vdlc`.
No reporting from `.github/workflows/vdlc-github-youtube.yml`; that workflow does not change.
No new secrets, no secret in the reporting step, and no changes to existing secret handling.
No changes to existing show stages beyond adding the reporting step and the notice files.

## Open questions
None
