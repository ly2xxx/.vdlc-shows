<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/run-trace.md#rules-for-every-piece,docs/run-trace.md#facts-the-plan-must-not-guess,docs/run-trace.md#piece-1@9bbd15c -->
# Intent: The run's notes

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
People operating a show cannot reconstruct what a run did: each command's log is separate, a stopped step leaves no account, and the reason a story, model call or rule was refused is scattered or lost. That makes failures slow to diagnose and makes two runs hard to compare. This piece gives the run a durable account without changing what an episode does.

## Outcome
When `RUN_NOTES` names a folder, each command leaves a structured notes file describing what it did, how long it took and why, with nested OpenTelemetry-shaped spans for steps, model calls and rule outcomes. The notes are safe to keep: secrets are redacted and other articles' text never leaves the episode's own folder. Without `RUN_NOTES`, nothing is written and the model is asked nothing extra. This is the first piece of `docs/run-trace.md`; it adds `vdlc_shows/trace.py` and `vdlc_shows/record.py`, keeps existing function arguments and answers (`llm.chat_json(prompt, model)` stays callable with two positional arguments), and changes no show file.

## Done when
- With `RUN_NOTES=notes`, each of the seven commands leaves `<n>-<command>[-<episode's folder>].json`, written at every span start and end, so a stopped step keeps what it had; without `RUN_NOTES`, no file is written and no extra model question is asked.
- The saved spans have name, trace/span ids, parent id, start/end, status/description, attributes and events, nested with the open span as parent; the command span is parented to `trace_id[:16]`; the same `RUN_URL` gives the same trace id across jobs; an error passing through marks `ERROR` with the error's type and a non-zero exit carries the `problem` words; `report.say` and `report.warning` are events, and `write` has spans for each story and each try.
- A model call is recorded with model, prompt, answer, input/output token counts and request count; private prompts are empty, other-article prompts keep only length, fingerprint and reason, a continuation keeps only its remainder plus the earlier span id, and a story's prompt stays private until it has an episode; model errors appear only as `type(error).__name__`.
- Rule outcomes are recorded as name, needed, found, passed and problems, in the existing rule order, and `check` returns the same answers as before; enough-facts, new-news and "fits the Short" rules are recorded where the design names them.
- Before saving, values of environment variables ending in `KEY`, `TOKEN`, `PASSWORD` or `SECRET`, plus `MAIL_USERNAME` and `MAIL_TO`, are replaced by `***` when 8 letters or longer; no header or setting is recorded; a span that fails strict validation saves name, ids, times and status only with one warning naming the field; an unwritable notes folder gives one `report.warning` and the run continues without that note; `pydantic` is added and pinned in both requirements files; the README documents `RUN_NOTES` and adds a short "The run's notes" part.
- New offline pytest tests in `tests/test_trace.py` and `tests/test_record.py`, with `test_llm.py`, `test_topics.py`, `test_short.py`, `test_scripts.py` and `test_write.py`, cover nested spans, an error, a stopped step, no notes folder, an unwritable folder, a wrong attribute, a key in a prompt, an answer and an event, and the recording points, without changing what existing tests assert.
- The existing tests still pass.

## Not in scope
- A server or library of OpenTelemetry, LiteLLM, LlamaIndex or OPA; LangGraph, Temporal or MCP.
- Moving the rules to a file, blocking an episode because of its record, or the YouTube workflow.
- A viewer, dashboard, retention rule, upload or backfill for old runs; later pieces of the run trace.
- Any new show function, show-specific behaviour, real show name, or change to a show's files; any redesign of function arguments or answers.

## Open questions
- The design gives one plain span name ("Write the script") but not all of them; assume each command uses its workflow stage title, with `pick` and `write` in stage 2 and `film` and `short` in stage 4.
- The design says the trace id is made from `RUN_URL` but not how; assume a stable 32-hex-digit hash so every job of a run agrees without talking.
- The secret rule does not say whether names are matched case-sensitively; assume yes, and that the 8-letter minimum applies to the value as written.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/run-trace.md#rules-for-every-piece`
- `docs/run-trace.md#facts-the-plan-must-not-guess`
- `docs/run-trace.md#piece-1`

