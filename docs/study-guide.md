# Study guide: the engine and the book's ideas

Which module of this engine shows which idea of the book 《企业级AgentOS架构设计与工程实践》 (许家誉, 清华大学出版社), which pull request built it, and what the real tool would add.

This was written from the book's table of chapters alone. Neither its text nor its code was at hand, so nothing here quotes it, and the chapter may say more or see it differently.

## The map

One phase of the work is one idea, and one pull request (PR). Open the PR to see only the lines of that idea.

| Phase | PR | Idea (chapter) | Read first | The practice to look for |
| :-- | :-- | :-- | :-- | :-- |
| 1.1 | [73](https://github.com/ly2xxx/.vdlc-shows/pull/73) | OpenTelemetry (8, 轨迹审计) | [`trace.py`](../vdlc_shows/trace.py), [`report.py`](../vdlc_shows/report.py) | Every step is a span with a start, an end, a status and a parent. It is hooked in where all commands pass, not in each of them |
| 1.2 | [74](https://github.com/ly2xxx/.vdlc-shows/pull/74) | Pydantic (2, 业务对象) | [`record.py`](../vdlc_shows/record.py) | Data has a declared shape, checked where it enters and leaves. An unknown field is an error, not a surprise later |
| 1.3 | [75](https://github.com/ly2xxx/.vdlc-shows/pull/75) | LiteLLM (4, 模型网关) | [`llm.py`](../vdlc_shows/llm.py) | One door to the model: what every question needs is done once, there. Whoever asks says what for, and whether the question may be shown |
| 1.4 | [76](https://github.com/ly2xxx/.vdlc-shows/pull/76) | OPA (7, 策略审批) | [`scripts.py`](../vdlc_shows/scripts.py) | A rule gives a decision as data: what it needed, what it found, yes or no. What happens next is decided elsewhere |
| 2.1 | [80](https://github.com/ly2xxx/.vdlc-shows/pull/80) | RAG, LlamaIndex (6, 文档证据) | [`sourced.py`](../vdlc_shows/sourced.py) | An answer names its evidence, and code checks that the evidence exists |
| 2.2 | [81](https://github.com/ly2xxx/.vdlc-shows/pull/81) | OpenTelemetry (8) | [`page.py`](../vdlc_shows/page.py) | Notes of many machines become one trace by a shared id. One trace, two readers: a program and a person |
| 2.3 | [82](https://github.com/ly2xxx/.vdlc-shows/pull/82) | OpenTelemetry (8) | [the workflow](../.github/workflows/vdlc-github-show.yml) | The notes are handed on also when a job fails, and never stop the run |

The same by module, with everything that changed in it:

| Module | What changed, for which idea, in which PR |
| :-- | :-- |
| [`trace.py`](../vdlc_shows/trace.py) | OpenTelemetry, [73](https://github.com/ly2xxx/.vdlc-shows/pull/73): keeps the spans, and saves them<br>Pydantic, [74](https://github.com/ly2xxx/.vdlc-shows/pull/74): checks each span before it is saved<br>LiteLLM, [75](https://github.com/ly2xxx/.vdlc-shows/pull/75): hides a private question, and shortens a repeated one<br>OPA, [76](https://github.com/ly2xxx/.vdlc-shows/pull/76): keeps the rules' decisions with the step<br>RAG, [80](https://github.com/ly2xxx/.vdlc-shows/pull/80): says whether notes are saved<br>OpenTelemetry, [81](https://github.com/ly2xxx/.vdlc-shows/pull/81): joins the notes of all machines |
| [`report.py`](../vdlc_shows/report.py) | OpenTelemetry, [73](https://github.com/ly2xxx/.vdlc-shows/pull/73): tells the trace what is printed |
| [`__main__.py`](../vdlc_shows/__main__.py) | OpenTelemetry, [73](https://github.com/ly2xxx/.vdlc-shows/pull/73): opens the first span of every command<br>OpenTelemetry, [81](https://github.com/ly2xxx/.vdlc-shows/pull/81): the command `trace` |
| [`record.py`](../vdlc_shows/record.py) | Pydantic, [74](https://github.com/ly2xxx/.vdlc-shows/pull/74): the shapes `Event`, `Call`, `Rule`, `Span`, `Notes`<br>RAG, [80](https://github.com/ly2xxx/.vdlc-shows/pull/80): `Evidence`<br>OpenTelemetry, [81](https://github.com/ly2xxx/.vdlc-shows/pull/81): `Run`, the whole trace |
| [`llm.py`](../vdlc_shows/llm.py) | LiteLLM, [75](https://github.com/ly2xxx/.vdlc-shows/pull/75): notes every question, its answer, time and tokens |
| [`topics.py`](../vdlc_shows/topics.py) | LiteLLM, [75](https://github.com/ly2xxx/.vdlc-shows/pull/75): says what its questions are for, and that they are private<br>OPA, [76](https://github.com/ly2xxx/.vdlc-shows/pull/76): the rules *Enough facts* and *new news*, for the day's list |
| [`write.py`](../vdlc_shows/write.py) | LiteLLM, [75](https://github.com/ly2xxx/.vdlc-shows/pull/75): a span for each story and each try<br>OPA, [76](https://github.com/ly2xxx/.vdlc-shows/pull/76): the rule *Enough facts*, for the story whose turn it is<br>RAG, [80](https://github.com/ly2xxx/.vdlc-shows/pull/80): asks for the evidence of a finished set |
| [`short.py`](../vdlc_shows/short.py) | LiteLLM, [75](https://github.com/ly2xxx/.vdlc-shows/pull/75): a span for the choice of the clips<br>OPA, [76](https://github.com/ly2xxx/.vdlc-shows/pull/76): says which clips were refused, and why |
| [`scripts.py`](../vdlc_shows/scripts.py) | OPA, [76](https://github.com/ly2xxx/.vdlc-shows/pull/76): six rules that say what they needed and found |
| [`sourced.py`](../vdlc_shows/sourced.py) | RAG, [80](https://github.com/ly2xxx/.vdlc-shows/pull/80): asks for the fact behind each line, and checks the answer |
| [`page.py`](../vdlc_shows/page.py) | OpenTelemetry, [81](https://github.com/ly2xxx/.vdlc-shows/pull/81): the page, and the short version for a comment |
| [`episode.py`](../vdlc_shows/episode.py) | OpenTelemetry, [81](https://github.com/ly2xxx/.vdlc-shows/pull/81): links the page in the pull request |
| [`vdlc-github-show.yml`](../.github/workflows/vdlc-github-show.yml) | OpenTelemetry, [82](https://github.com/ly2xxx/.vdlc-shows/pull/82): hands the notes from job to job |

The design is [`run-trace.md`](run-trace.md). What differs from it, and why, is in the build logs of [piece 1](../sdlc/features/008-run-trace-piece-1-the-run/build-log.md) and [piece 2](../sdlc/features/009-run-trace-piece-2-the-page/build-log.md).

## Before the code: one run to read

Read [the page of an example](example-run/how-it-was-made.md), and then [its `run.json`](example-run/run.json). Everything on the page comes from that file. The show, its news and its set are made up for this guide, and a stand-in answered for the model, but the engine's own commands did the rest.

Three questions to answer from the page:

1. Which rule refused the first try, what did it need and what did it find?
2. Which line of the set has no fact behind it? Is that a joke or a claim?
3. Why was the chair on holiday not on the list?

Then find the same three things in `run.json`: look for `"passed": false`, for `"facts": []`, and for `Enough facts`.

Each new episode of the real shows has the same two files. Its pull request links the page as "How this episode was made".

## Without a key

The tests' invented show needs no news site, and a missing key is a failure worth looking at. In bash, with the packages of `requirements.txt` installed:

```bash
export RUN_NOTES=notes PYTHONDONTWRITEBYTECODE=1
python -m vdlc_shows find --show tests/fixtures/show --out-dir out --date 2026-12-22
python -m vdlc_shows pick --show tests/fixtures/show --body-file out/topics.md --pick 1 --out out/topic.json
python -m vdlc_shows write --show tests/fixtures/show --pick out/topic.json --root out/episodes --made out/made.json
cat notes/2-write.md
```

The last file says that the model did not answer, in which try of which story, and that so the whole command failed.

## Six stops, in this order

Each is about ten minutes: the idea, what to read, a small thing to try, and the real tool.

### 1. OpenTelemetry: a span for every step

**The idea.** A program that only prints lines makes you guess what belongs together. A span is one step with a parent, so the lines become a tree: a try belongs to a story, the story to a command, the command to the episode.

**Read** in `trace.py`: `span`, then `stage`, then `_save`. Then `main` at the end of `__main__.py`, where every command gets its first span, and `on_say` in `report.py`, through which all that is printed becomes an event without one changed line elsewhere.

**Try**: in `span`, find what happens when an error passes through. Who notes it, and who handles it?

**The real tool**, the same two steps:

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))   # another exporter sends them to a server
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("vdlc_shows")

with tracer.start_as_current_span("Story 1") as story:
    story.set_attribute("title", "A Kettle Learns to Whistle")
    with tracer.start_as_current_span("Try 1") as attempt:
        attempt.set_status(trace.StatusCode.ERROR, "1 problem(s)")
```

What it prints has our names: `trace_id`, `span_id`, `parent_id`, `start_time`, `end_time`, `status`, `attributes`, `events`. It adds a server with a page to search and compare runs, and ready-made spans for many libraries.

### 2. Pydantic: the shape of the record

**The idea.** A dictionary takes anything, also a misspelt name. A model says once what a thing is, and refuses the rest with the name of the wrong field.

**Read** `record.py` from top to bottom. It is short, and it is the best page to have open for the other stops. Then `_checked` in `trace.py`: a note that doesn't fit costs that note, never the episode.

**Try**: `python -c "from vdlc_shows.record import Rule; Rule(name='length', needed='120 seconds', found=96, passed='no', problems=[])"`. Then see `strict=True` in the class `Strict`.

**The real tool** is used here as it is. It is the one library that this work added.

### 3. LiteLLM: one door to the model

**The idea.** When many places call a model, each has its own way to count, to retry and to fail. With one door, that is written once, and so is a new rule for all of them.

**Read** `llm.py`: `chat_json` opens the span, `_ask` tries twice, `_send` is the only line that leaves the machine. Then `_shown` in `trace.py`: how a question that holds other people's articles keeps its length and its fingerprint, but not its words.

**Try**: find every caller with `grep -n "chat_json(" vdlc_shows/*.py`, and the span around each. That name is what you see on the page.

**The real tool** speaks to many services with one call, and goes to the next when one fails:

```python
from litellm import Router

router = Router(
    model_list=[
        {"model_name": "writer", "litellm_params": {"model": "ollama_chat/deepseek-v4.1-flash:cloud"}},
        {"model_name": "spare", "litellm_params": {"model": "openai/another-model"}},
    ],
    fallbacks=[{"writer": ["spare"]}],
)
answer = router.completion(model="writer", messages=[{"role": "user", "content": "Write a set."}])
print(answer.choices[0].message.content, answer.usage.prompt_tokens)
```

It can also run as a server with budgets and a key for each user. We have one service and one key, so the idea was enough.

### 4. OPA: every rule says what it needed and what it found

**The idea.** "Refused" is not an explanation. A decision that names the rule, what it needed and what it found can be shown, counted and argued with. And the rule doesn't know what its "no" will lead to.

**Read** `rules` in `scripts.py`, where six rules give six decisions, and `check` below it, which makes the list of problems for the model out of them. Then `ask` in `write.py`: there, and only there, a "no" becomes another try.

**Try**: change `seconds` in a copy of `tests/fixtures/show/show.toml`, and see which decision changes.

**The real tool** has the rules in files of their own, in a language called Rego, so that people who don't write Python can read and change them:

```rego
package show

deny contains msg if {
	input.seconds < data.limits.shortest
	msg := sprintf("the set runs about %d seconds; it must run at least %d", [input.seconds, data.limits.shortest])
}

deny contains msg if {
	some number in input.numbers
	not number in input.facts
	msg := sprintf("number %d is not in the facts", [number])
}

allow if count(deny) == 0
```

Ours stay in Python for now. Moving them to a file would come first if we went further here.

### 5. RAG: the fact behind every line

**The idea.** A model says true and invented things in the same voice. When it must name the evidence for each line, the lines without any stand out.

**Read** `sourced.py`: `numbered` gives every fact a number, `QUESTION` asks for those numbers, `_evidence` believes none of them before it has checked that they exist.

**Know its limit**: the check proves that fact 7 exists, not that the line tells it fairly. That still needs a reader, and the page puts the lines without a fact first for them.

**The real tool**, LlamaIndex, is for more text than fits in one question. It cuts documents into pieces, finds the few that match, and keeps which ones it used:

```python
from llama_index.core import Document, VectorStoreIndex

index = VectorStoreIndex.from_documents([Document(text=fact, metadata={"number": n}) for n, fact in enumerate(facts, 1)])
answer = index.as_query_engine(similarity_top_k=2).query("How often did the kettle whistle?")
for source in answer.source_nodes:
    print(source.metadata["number"], source.text)
```

It needs a model for the search too (an embedding model). Our fact sheets are a page or two, so the writer gets all of it, and nothing has to be searched.

### 6. OpenTelemetry again: many machines, one trace

**The idea.** Each job of a run has its own machine, and they never talk about the trace. They all make the same id from the same thing, the run's address, so their notes fit together afterwards.

**Read** `trace_id` and `join` in `trace.py`, then `page.py`. In the workflow, look for "Hand the notes on": `if: always()`, because a run that failed is the one you want to read.

**Try**, after the commands above: damage one file and join the rest. The broken one is named, and nothing stops.

```bash
echo broken > notes/2-pick.json
python -c "from pathlib import Path; from vdlc_shows import trace; run = trace.join(Path('notes'), 'Test Night', 'a-try'); print(run.missing, [one.name for one in run.spans])"
```

**The real tool** passes the id from machine to machine in a header (`traceparent`), and its Collector takes the notes of all of them.

## What the engine does by hand, and the later chapters

These were left as they are. Each is a place to look at with the book open.

| Chapter | In the engine today | What the tool would change |
| :-- | :-- | :-- |
| 3 · LangGraph (状态图) | `run`, `_story` and `ask` in `write.py`: write, check, go back with the problems, up to three times; then the next story | The steps and the ways between them become a graph you can draw, stop and go on with |
| 5 · MCP (工具接入) | A show's `sources.py`, called by our code at fixed moments | The model could ask for a source itself, and other programs could use the same one |
| 7 · Approval (审批) | A person merges the pull request, or replies `/publish public` | The same, with who may approve what in a rule |
| 9 · Temporal (长任务恢复) | Six jobs that hand files on. A failed one can be run again by hand, with the files of the ones before it, for a day | A run that remembers where it was, on any machine, for days |
| 10 to 12 · The platform | GitHub: the hours, the machines, the keys and the page | A service of your own, for a show that doesn't live on GitHub |
