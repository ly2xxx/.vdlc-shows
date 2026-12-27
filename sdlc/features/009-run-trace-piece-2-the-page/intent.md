<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/run-trace.md#rules-for-every-piece,docs/run-trace.md#facts-the-plan-must-not-guess,docs/run-trace.md#done,docs/run-trace.md#piece-2@e0de3ca -->
# Intent: Run Trace Piece 2: The Page in Every Pull Request

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The people reviewing an episode’s pull request can see the scripts and books, but not how the episode was made. The evidence behind each line, the choice of story and Short clips, the failed tries, the model calls and the omissions are scattered across notes from separate machines. Checking those raw files costs reviewers time and is especially awkward on a phone, so it is harder to trust, correct or reject an episode.

## Outcome
Every pull request can link to a single “How this episode was made” page that anyone can read on a phone. The page brings together the run notes from every machine and shows the story and Short choices, the fact behind each news line, failed rules, model calls and omissions, while keeping private prompts and other articles’ text out. The engine can also write `run.json` and `how-it-was-made.md` beside the first book, save a short version beside each notes file, and have the existing episode report link the page when it exists. The page most likely belongs in `page.py`, with the fact evidence in `sourced.py` and the joined run in `trace.py`.

## Done when
- When notes are being saved, each finished script gets recorded evidence for its lines about the news: `sourced.numbered` numbers every fact line across sections, `sourced.evidence` asks the model once for the fact numbers behind each news line, our code drops unknown lines and facts, `record.Evidence` and the span’s `evidence` carry the mapping, and the rules “named facts exist” and “every line about the news has a fact” are recorded; `write` never changes or refuses a script because of this.
- `trace.join` reads every job’s notes into one run record with version, trace id, show, episode, run URL, warnings for files that cannot be read, and an “Episode” span from the first start to the last end before the other spans by time; `page.page` renders a phone-readable Markdown page with the steps and times, the chosen story and passed-over stories with the rules that stopped them, each try and its failed rules with a refused set folded, where each line comes from with the start of its fact and lines without facts first, the Short’s clips and why, each model question with its time and tokens and its prompt folded in a code fence no text can close, and what is left out and why.
- `short_version(notes)` summarises the steps, tries and failed rules in at most 12,000 letters without any prompt or answer, and `trace` saves it as Markdown beside each notes file; the command `trace --show --made --notes` writes `run.json` and `how-it-was-made.md` into the first book’s folder, and `episode.report` links that page under the table when it is there.
- The workflow sets `RUN_NOTES` to `hand-notes/run-notes`; each stage’s job uploads `hand-notes` as `work-trace-…` with `if: always()`, `continue-on-error`, one-day retention and before “Say why it failed”, including after a failure and without a file; `publish` runs `trace` before `report` and, if that fails, warns and opens the pull request as today; when no pull request opened, the reporting job puts the folded short versions into its comment; no job gets a new permission.
- Private non-JSON answers are left out like their questions; a command with `--episode` gives its span the `episode` attribute; outside text containing Markdown, HTML, a mention or backticks stays text; `README.md` documents the command, the two files and what the page has; the named tests, `test_project.py`, `test_workflow.py`, `test_rehearsal.py`, `actions.py` and `stand_in.py` are updated, and no key or other article’s text appears in `run.json` or the page.
- The existing tests still pass.

## Not in scope
- A server or library of OpenTelemetry, LiteLLM, LlamaIndex or OPA; LangGraph, Temporal or MCP.
- Moving the rules to a file, blocking an episode because of its record, or changing the YouTube workflow.
- A new show name, sport, feed or company; changing a show’s files or needing a new show function.
- Recording headers, settings, keys or other articles’ text outside the episode’s own folder; showing private prompts or answers in the short versions.
- Redesigning functions’ arguments or answers, or changing an existing test’s assertions unless a named test changes.
- A wide table, a server-rendered page or visual assets beyond the required Markdown page.

## Open questions
- The design names the page’s contents but not its exact section order or headings. Assumption: `page.page` follows the design’s order, uses folded sections for long content, and needs no visual assets.
- The design does not say what address to use for the page when `REPO` or `REF` is absent. Assumption: reuse the existing episode address logic; when no address can be built, link only the run URL or omit the link.
- The design says a private non-JSON answer is left out like the question, but not whether its length or fingerprint is kept. Assumption: neither the answer text nor a fingerprint or length of it is kept.
- The design gives `short_version(notes)` a 12,000-letter limit but not its exact wording or truncation. Assumption: it is a plain Markdown summary of steps, tries and failed rules, with no prompts or answers, cut to the limit.
- The design says the reporting job puts short versions into its comment when no pull request opened, but not which existing job. Assumption: the existing reporting job that already comments after a failure, where it can access the uploaded notes.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/run-trace.md#rules-for-every-piece`
- `docs/run-trace.md#facts-the-plan-must-not-guess`
- `docs/run-trace.md#done`
- `docs/run-trace.md#piece-2`

