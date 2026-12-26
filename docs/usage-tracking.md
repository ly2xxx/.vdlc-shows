# Usage tracking

The licensor counts which repositories use vdlc, so each run reports its repository's name. This
engine's show workflow sends that report, and a notice says so. It is built in one piece.

## Rules for every piece

- **What is sent**: `{"repository":"owner/repo","product":"vdlc"}`, two fields and nothing else. Never
  code, prompts, pictures, keys or a workflow's name.
- **It never stops a run**: 10 seconds at most, one try, and a warning when it fails.
- **No secret** is named in the step or sent.
- **One ping for each workflow run** that does something, a reply in a pull request included.
- **The notice and the step come together**: `LICENSING.md` is on the default branch no later than
  the first ping.
- **Tests never send a real ping.** A test that runs the step puts a stand-in `curl` first in `PATH`.
- **Posting to YouTube reports nothing.** `vdlc-github-youtube.yml` doesn't change.
- **Never in scope**: a switch to turn it off, retries, counting each workflow apart, the endpoint.

## Facts the plan must not guess

Read from the code on 2026-12-26. Use these exactly.

- `.github/workflows/vdlc-github-show.yml` sets `REPO: ${{ github.repository }}` for the whole workflow.
  Its first job, `find`, is skipped for a picked story; the second, `write`, `needs: find` and runs
  then on its own. The first step of both is a checkout.
- `tests/test_workflow.py` checks every step: it has a `name`, no `${{` inside `run`, and
  `secrets.` only in the steps it lists.
- `tests/test_rehearsal.py` runs the workflow's real scripts, with stand-ins in a folder that comes
  first in `PATH`. The stand-ins are written in `Rehearsal.__init__`, a dictionary of name and
  script: `python`, `gh`, `sudo`, `pip`. `STAND_IN_CALLS` is the folder they write to,
  `STAND_IN_FAILS` the words of what fails, and `Rehearsal.told(name)` reads a file from it. Without
  a stand-in `curl` this step would send real pings from every test run.
- `RUNS` in that file has the rehearsed runs: `daily` runs `find` and `write`; `pick` and `by hand`
  skip `find`; `quiet` skips `write`. `rehearsal.run.logs[<job's name>]` has a job's output.
- `tests/actions.py` reads a step's `if:` such as `needs.find.result == 'skipped'` as it is.
- `tests/test_project.py` forbids the names of real and invented shows in `templates` and `.github`.
- The step below was tried in both jobs with a stand-in `curl`: each of `daily`, `pick`, `by hand`
  and `quiet` sent exactly one ping, and the existing tests passed.

## Piece 1: Every run reports its repository

A user reads in `LICENSING.md`, the README and the workflow they copy what a run reports, and each
run reports it once.

- **`LICENSING.md`**, a new file with exactly this text:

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

- **`README.md`**, "Licence" section: one sentence more, "Each run reports its repository's name:
  [Usage tracking](LICENSING.md#usage-tracking)."
- **`templates/show.yml`**: one more comment line before `name:`,
  `# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-shows/blob/main/LICENSING.md#usage-tracking`
- **The step**, the first one of `find`, before the checkout:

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

  The same step is the first of `write`, with one line more after its name:
  `if: needs.find.result == 'skipped'   # the first job reports a daily run`.
- **Tests**. In `tests/test_rehearsal.py`: a stand-in `curl` that writes its arguments as a line to
  `curl.txt`, and exits with 22 when `STAND_IN_FAILS` has the word `ping`; put that word in one
  rehearsed run whose results are checked already, such as `trouble`. A test that each of `daily`,
  `pick`, `by hand` and `quiet` sent exactly one ping, whose body, read as JSON, is
  `{"repository": "owner/studio", "product": "vdlc"}`, with `--max-time 10`; and that the run where it
  fails has the warning in its log and goes on. In `tests/test_workflow.py`: the step is the first
  of `find` and of `write`, both scripts and URLs are the same, it names no secret, and no step of
  another job uses `PING_URL`. In `tests/test_project.py`: `LICENSING.md` has "Usage tracking" and
  names `owner/repo`, `vdlc`, "Nothing else is", "private repository" and "can't be turned off";
  the README links `LICENSING.md#usage-tracking`; the template's opening comment names it.
