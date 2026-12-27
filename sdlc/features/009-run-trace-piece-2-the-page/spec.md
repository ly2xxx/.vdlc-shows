<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/run-trace.md#rules-for-every-piece,docs/run-trace.md#facts-the-plan-must-not-guess,docs/run-trace.md#done,docs/run-trace.md#piece-2@bda945e -->
## Summary

This change adds a generated “How this episode was made” Markdown page that reviewers can read on a phone from the episode’s pull request. It records fact evidence while scripts are written, joins all jobs’ run notes into `run.json`, writes short summaries beside each notes file, and carries the notes through the GitHub Actions workflow without blocking the episode.

## Behaviour

1. Given a `facts` dictionary with `sections` containing `lines`, when `sourced.numbered(facts)` is called, then it returns one `(number, section_title, text)` tuple for every line in section order, with `number` starting at 1 and continuing across section boundaries.

2. Given notes saving is on and a finished script with at least one line about the news, when `sourced.evidence(show, script, facts)` is called, then it calls `llm.chat_json(prompt, model)` once with exactly two positional arguments and a prompt whose first line starts with `Name the facts`.

3. Given the model’s answer names a part or line that is not in the script, when `sourced.evidence` parses the answer, then no returned `record.Evidence` entry has that part or line.

4. Given the model’s answer names a fact number that is not in `sourced.numbered(facts)`, when `sourced.evidence` parses the answer, then that fact number is absent from the returned `record.Evidence` entries.

5. Given a script line that is a joke or the comic’s own life rather than a line about the news, when `sourced.evidence` returns, then no `record.Evidence` entry has that line.

6. Given evidence for a finished script, when its span is saved, then `Span.evidence` contains `record.Evidence` entries and no entry names a line or fact that does not exist.

7. Given evidence for a finished script, when its span is saved, then `Span.rules` contains rules named `named facts exist` and `every line about the news has a fact`.

8. Given `RUN_NOTES` does not name a folder, when `write` finishes a script, then `trace.saving()` is false, `sourced.evidence` is not called, and no evidence is added to the script’s span.

9. Given `sourced.evidence` returns any result, including unknown facts or an empty list, when `write` saves the script, then the saved script and the write pass/refuse decision are the same as they would be without evidence.

10. Given a notes folder containing valid notes from one or more jobs, when `trace.join(folder, show, episode)` is called, then it returns a `record.Run` with `version == 1`, the notes’ `trace_id`, the supplied `show` and `episode`, the run URL, a `missing` list, and `spans` including the `Episode` span.

11. Given a notes file in the folder that cannot be read, when `trace.join` runs, then it adds that file to `Run.missing`, emits one `report.warning`, and still returns a `Run` containing the readable notes.

12. Given readable spans with start and end times, when `trace.join` builds the run, then the first span is named `Episode`, starts at the earliest start time, ends at the latest end time, and the remaining spans follow in ascending start-time order.

13. Given a `record.Run`, when `page.page(run, books)` returns Markdown, then it presents the steps with their times.

14. Given a run whose notes record the chosen story and stories passed over, when `page.page` renders, then it presents the chosen story and, for each passed-over story, the rule that stopped it.

15. Given a run whose notes record tries and failed rules, when `page.page` renders, then it presents each try with its failed rules and folds a refused set inside a `<details>` section.

16. Given evidence entries and numbered facts, when `page.page` renders, then lines without facts appear before lines with facts, and each line with facts shows the fact number and the start of that fact’s text.

17. Given a run whose notes record the Short’s clips and how, when `page.page` renders, then it presents each clip and the reason for the choice.

18. Given spans with calls, when `page.page` renders, then each question appears with its span time and input/output token counts, and its prompt is inside a code fence whose fence length does not occur in the prompt.

19. Given a run with `missing` files and private spans, when `page.page` renders, then it presents what is left out and why.

20. Given outside text containing Markdown, HTML, a mention or backticks, when `page.page` or `episode.report` renders it, then the text appears literally and does not become active Markdown, HTML, a mention link or a fence delimiter.

21. Given a private question whose model answer is not JSON, when notes, `run.json`, the page and short versions are written, then neither the question text nor the answer text appears in them.

22. Given a `record.Notes` with calls, when `trace.short_version(notes)` returns, then the result is at most 12,000 letters and contains the steps, tries and failed rules but no prompt or answer text.

23. Given a notes folder, when `trace` saves short versions, then each notes file `<stem>.json` has a `<stem>.md` beside it whose text is `trace.short_version(Notes.model_validate_json(...))`.

24. Given a `made.json` whose first book folder exists, when `trace --show <show> --made <made> --notes <notes>` runs, then it writes `run.json` and `how-it-was-made.md` into that first book folder.

25. Given the first book folder contains `how-it-was-made.md`, when `episode.report` returns Markdown, then a link to that page appears under the table.

26. Given the first book folder does not contain `how-it-was-made.md`, when `episode.report` returns Markdown, then no such page link appears.

27. Given a command run with `--episode <folder>`, when its span is saved, then the span’s `attributes` contains `episode` equal to the folder’s name.

28. Given the workflow file, when a stage job runs, then the environment contains `RUN_NOTES` set to `hand-notes/run-notes`.

29. Given each stage job in the workflow, when its steps are read, then there is an upload step for `hand-notes` whose artifact name starts with `work-trace-`, with `if: always()`, `continue-on-error`, `retention-days: 1`, placed before the step named `Say why it failed`.

30. Given a stage job where the stage failed or produced no file in `hand-notes`, when the workflow reaches the upload step, then the upload step still runs and does not stop the job.

31. Given the `publish` job, when its steps are read, then `trace` runs before `report`.

32. Given `trace` fails in `publish`, when the workflow continues, then it emits a warning and still opens the pull request as today.

33. Given no pull request opened, when the reporting job comments, then the comment contains the short versions from the uploaded notes inside a folded section.

34. Given the workflow file before and after this change, when job permissions are compared, then no job has a new permission.

35. Given an environment variable whose name ends in `KEY`, `TOKEN`, `PASSWORD` or `SECRET`, or is `MAIL_USERNAME` or `MAIL_TO`, with a value of 8 letters or more, when notes or page content is saved, then that value is replaced by `***`.

36. Given a story prompt containing another article’s text, when its private question is saved, then the saved prompt is empty, its length and SHA-256 are kept, and the other article’s text does not appear in `run.json` or the page.

37. Given a failure in `trace.py`, `record.py`, `sourced.py` or `page.py` during a run, when the command continues, then it emits one `report.warning` and the episode continues without that note.

38. Given `README.md`, when read, then it documents the `trace` command, `run.json`, `how-it-was-made.md` and the page’s contents.

39. Given a workflow step guarded by `if: always()` after a preceding failed step, when `tests/actions.py` runs the workflow, then that step runs.

40. Given a workflow step with `continue-on-error`, when that step fails, then `tests/actions.py` continues the job.

41. Given a model prompt whose first line starts with `Name the facts`, when `tests/stand_in.py` answers it, then it returns fact evidence without network access.

42. Given `tests/test_rehearsal.py`, when the rehearsal runs, then it checks a day’s `run.json` and page, a story that failed before a passing one, a failed run’s comment with short versions, and the absence of a key and of another article’s text from those outputs.

43. Given the repository tests, when `python -m pytest -q` runs offline, then all existing tests pass and the named tests plus new `tests/test_sourced.py`, `tests/test_page.py` and `tests/test_episode.py` pass.

## Interfaces

**`vdlc_shows/record.py`**

```python
class Evidence(Strict):
    part: int
    line: int
    facts: list[int]


class Span(Strict):
    # existing fields unchanged
    evidence: list[Evidence] = Field(default_factory=list)


class Run(Strict):
    version: Literal[1]
    trace_id: str = Field(pattern="^[0-9a-f]{32}$")
    show: str
    episode: str
    run_url: str
    missing: list[str] = Field(default_factory=list)
    spans: list[Span] = Field(default_factory=list)
```

**`vdlc_shows/sourced.py`** (new)

```python
def numbered(facts: dict) -> list[tuple[int, str, str]]
def evidence(show: Show, script: dict, facts: dict) -> list[Evidence]
```

**`vdlc_shows/trace.py`**

```python
def saving() -> bool
def join(folder: Path, show: str, episode: str) -> Run
def short_version(notes: Notes) -> str
```

The existing `trace.stage(command: str, episode: str)` signature is unchanged; when `episode` is non-empty, the saved span sets `attributes["episode"]` to the folder’s name.

**`vdlc_shows/page.py`** (new)

```python
def page(run: Run, books: list[dict]) -> str
```

**`vdlc_shows/__main__.py`**

```python
def _trace(args: argparse.Namespace) -> int
```

The command parser registers `trace` with `--show`, `--made` and `--notes`.

**`vdlc_shows/episode.py`**

The existing signature is unchanged:

```python
def report(show: Show, made: Path, out_dir: Path, links: dict | None = None, skipped: tuple[str, ...] = ()) -> str
```

`report` adds the page link under the table when the first book folder contains `how-it-was-made.md`.

**`.github/workflows/vdlc-github-show.yml`**

Add `RUN_NOTES: hand-notes/run-notes`. Each stage job uploads `hand-notes` as a `work-trace-…` artifact with `if: always()`, `continue-on-error`, `retention-days: 1`, before `Say why it failed`. `publish` runs `trace` before `report`.

**`tests/actions.py`**

`Expression._call(self, name: str, values: list) -> object` recognises `always()`. Step execution honours `continue-on-error`.

**`tests/stand_in.py`**

`chat(prompt, model)` recognises prompts whose first line starts with `Name the facts`.

## Out of scope

- A server or library of OpenTelemetry, LiteLLM, LlamaIndex or OPA; LangGraph, Temporal or MCP.
- Moving the rules to a file, blocking an episode because of its record, or changing the YouTube workflow.
- A new show name, sport, feed or company; changing a show’s files or needing a new show function.
- Recording headers, settings, keys or other articles’ text outside the episode’s own folder; showing private prompts or answers in the short versions.
- Redesigning functions’ arguments or answers, or changing an existing test’s assertions unless a named test changes.
- A wide table, a server-rendered page, or visual assets beyond the required Markdown page.

## Open questions

- The design names the page’s contents but not its exact section headings. Assumption: `page.page` follows the design’s order, uses folded sections for long content, and needs no visual assets.
- The design does not say what address to use for the page when `REPO` or `REF` is absent. Assumption: reuse the existing episode address logic; when no address can be built, link only the run URL or omit the link.
- The design says a private non-JSON answer is left out like the question, but not whether its length or fingerprint is kept. Assumption: neither the answer text nor a fingerprint or length of it is kept.
- The design gives `short_version(notes)` a 12,000-letter limit but not its exact wording or truncation. Assumption: it is a plain Markdown summary of steps, tries and failed rules, with no prompts or answers, cut to the limit.
- The design says the reporting job puts short versions into its comment when no pull request opened, but not which existing job. Assumption: the existing failure-reporting job that already comments after a failure, where it can access the uploaded notes.
- The exact JSON shape returned for the `Name the facts` prompt is not given. Assumption: `sourced.evidence` fixes one shape in the implementation and `tests/test_sourced.py` pins it; this spec only requires one model call and dropping unknown lines and facts.
- The `record.Evidence` part and line numbering base is not stated. Assumption: one-based, matching the existing Short clip part and line numbers in `script.json`.
- If `made.json` has no book folder, the design does not say where `trace` writes. Assumption: `trace` warns once and writes neither `run.json` nor `how-it-was-made.md`.
