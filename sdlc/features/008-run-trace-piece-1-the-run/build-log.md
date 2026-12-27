# Build log

## Phase 1: OpenTelemetry (chapter 8): a span for every step.

Status: done.

Files: `vdlc_shows/trace.py`, `vdlc_shows/report.py`, `vdlc_shows/__main__.py`, `README.md`, `tests/test_trace.py`.

`trace.py` keeps a span, in the shape of OpenTelemetry, for each step of the seven commands that make an episode, and saves them in `RUN_NOTES` at each start and end. `report.py` tells it what is said and warned, and still imports nothing of the engine.

- `python -m pytest tests/test_trace.py tests/test_project.py -v`: 20 passed.

Deviations:

- The exit code alone decides whether a command failed, as the design says. The plan would also mark a command that named a `problem` and then succeeded, which `write` does when a first story fails and a later one passes.
- `pick` is "Read the pick" and `short` is "Film the Short", so that two steps of one stage can be told apart.
- Without `RUN_URL` the trace id is made from the folder of the notes, not at random, so that commands run by hand still belong together.
- `private` is a field of the saved span: it is the reason the design asks for.
- `trace.failed(why)` and `trace.ended(code)` are two small functions more, for a step that went wrong without an error being raised.
- The spans of `write` are in phase 3, where the plan has that file.

## Phase 2: Pydantic (chapter 2): the shape of the record.

Status: done.

Files: `vdlc_shows/record.py`, `vdlc_shows/trace.py`, `requirements.in`, `requirements.txt`, `tests/test_record.py`, `tests/test_trace.py`.

`record.py` has the models `Event`, `Call`, `Rule`, `Span` and `Notes`, which refuse a field that is missing, unknown or of another kind. `trace.py` makes them and checks each span again when it saves; one that doesn't fit is saved with its name, ids, times and status alone, and a warning names the field.

- `python -m pytest tests/test_record.py tests/test_trace.py tests/test_project.py -v`: 34 passed.

Deviations:

- Times are `AwareDatetime`, not text, so a text that is no time is refused and piece 2 can compare them. In the file they look the same.
- What a bare span leaves out has a default in `Span`, so that a file with such a span can be read again.
- `Span` has the field `private` itself, so no wrapper around it is needed. `Call.answer` may also be text: the model's words when they were not the JSON that was asked for.
- `Call.prompt_letters` and `prompt_sha256` are always those of the whole question.

## Phase 3: LiteLLM (chapter 4): one door to the model.

Status: done.

Files: `vdlc_shows/llm.py`, `vdlc_shows/trace.py`, `vdlc_shows/topics.py`, `vdlc_shows/short.py`, `vdlc_shows/write.py`, `tests/stand_in.py`, `tests/conftest.py`, `tests/test_llm.py`, `tests/test_topics.py`, `tests/test_short.py`, `tests/test_write.py`, `tests/test_trace.py`.

Every question goes through `llm.chat_json`, which opens "Ask the model" and notes the question, the answer, the tokens and the number of requests; the request itself is `llm._send`. When the notes are saved, a private question loses its words, and one that begins with an earlier question keeps only the rest.

- `python -m pytest tests/test_llm.py tests/test_topics.py tests/test_short.py tests/test_write.py tests/test_trace.py tests/test_record.py tests/test_rehearsal.py -v`: 229 passed.

Deviations:

- There is one way to hide a question, `private`, with the reason in it. It keeps the length and the fingerprint, as the design says for other articles' text; the plan would have emptied both for a story without an episode and used a second mark for articles.
- A story is made public with `story.private = ""`, so `trace.mark_public` is not needed. The call is filled in by `llm.py` itself, so `trace.py` has no helpers for it.
- `continues` names the first question with the same words, not the latest, so its text is always whole there.
- The spans are "Story 2" and "Try 1", with the story's title and the language as attributes.
- `Call`, `Event` and `Span` are made with `model_construct`, unchecked: they are checked when they are saved, so an odd text can't stop a step.
- `tests/conftest.py`: `RUN_NOTES` is one of the variables that every test starts without. The fixture of `test_write.py` replaces `_send` when notes are saved.

## Phase 4: OPA (chapter 7): every rule says what it needed and what it found.

Status: done.

Files: `vdlc_shows/scripts.py`, `vdlc_shows/trace.py`, `vdlc_shows/write.py`, `vdlc_shows/topics.py`, `vdlc_shows/short.py`, `tests/test_scripts.py`, `tests/test_write.py`, `tests/test_topics.py`, `tests/test_short.py`, `tests/test_trace.py`.

`scripts.rules` asks the six rules of a set one by one and gives a decision for each: its name, what it needed, what it found, whether it passed and its problems. `check` reads its list of problems from them, as before, and records them on the try. "Enough facts", "new news" and "fits the Short" are recorded where they were already decided.

- `python -m pytest tests/test_scripts.py tests/test_write.py tests/test_topics.py tests/test_short.py tests/test_trace.py tests/test_record.py -v`: 251 passed.
- The old and the new `check` gave the same answers on 2,000 damaged scripts: the invented show's and the last four episodes of two real shows.
- The full check (`--full`): the Verify blocks of all four phases passed. In the whole suite three tests failed where it was built, as they do on `main` there: `test_aloud.py` twice for the package `misaki`, and `test_mail.py` once for `markdown`. The checks on GitHub install both.

Deviations:

- When the shape is wrong, "the show's own" is still in the list, not passed, without problems, and with "not asked, because the shape is not right" as what it found.
- The test of `Rule` itself is in phase 2, where the model is.
- What a rule needed and found is text in every rule, so that a page can show it as it is.
