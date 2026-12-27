"""The fact behind every line of a set.

The book's idea: RAG (chapter 6), answers that show their evidence. LlamaIndex cuts documents into pieces, finds the few that fit a question, gives
the model those, and keeps which piece an answer came from. A fact sheet is short enough to give whole, so there is nothing to search; what this
takes over is the evidence. Every fact has a number, the model names the numbers behind each line, and our code checks that they exist.
Left out: cutting up documents, embeddings, the index and the search. And its limit: it says where a line comes from, not that it tells it fairly.
"""
from __future__ import annotations

from . import llm, trace
from .record import Evidence, Rule
from .report import warning
from .settings import Show

QUESTION = """Name the facts
Below are the numbered facts of a news story and the lines of a stand-up set about it. Each line begins with its part and its number in that part.
For every line that says something about the news, give the numbers of the facts that say the same. If a line says something about the news that no
fact says, give it with an empty list: that is the most important thing to find. Leave out lines that are only a joke, a greeting, a question to the
room or the comic's own life.

The facts:
{facts}

The set:
{lines}

Answer JSON: {{"lines": [{{"part": 1, "line": 2, "facts": [3, 5]}}, {{"part": 4, "line": 1, "facts": []}}]}}
"""


def numbered(facts: dict) -> list[tuple[int, str, str]]:
    """Every line of the fact sheet with its number, from 1, and the title of its section."""
    lines = [(str(section.get("title") or ""), str(line)) for section in facts.get("sections") or [] for line in section.get("lines") or []]
    return [(number, title, " ".join(line.split())) for number, (title, line) in enumerate(lines, 1)]


def prompt(script: dict, facts: dict) -> str:
    said = [f"part {i}, line {j}: {line['text']}" for i, segment in enumerate(script["segments"], 1) for j, line in enumerate(segment["lines"], 1)]
    return QUESTION.format(facts="\n".join(f"{number}. [{title}] {text}" for number, title, text in numbered(facts)), lines="\n".join(said))


def evidence(show: Show, script: dict, facts: dict) -> list[Evidence]:
    """The facts behind each line about the news, as the model names them and as far as they exist. It never changes or refuses a set."""
    with trace.span("Name the facts", language=script.get("lang") or "en") as step:
        try:
            step.evidence = _evidence(llm.chat_json(prompt(script, facts), show.text_model), script, facts)
        except Exception as error:   # the service, or an odd script: an episode doesn't need this
            trace.failed(type(error).__name__)
            warning("The run's notes", f"no facts are named behind the lines ({type(error).__name__}); the run goes on")
        return step.evidence


def _evidence(answer: object, script: dict, facts: dict) -> list[Evidence]:
    """The model's answer without what doesn't exist. Two rules are noted: whether all it named exists, and whether every line has a fact."""
    most, sizes = len(numbered(facts)), [len(segment["lines"]) for segment in script["segments"]]
    listed, out, wrong = answer.get("lines") if isinstance(answer, dict) else None, {}, []
    for one in listed if isinstance(listed, list) else []:
        part, line, named = (one.get("part"), one.get("line"), one.get("facts")) if isinstance(one, dict) else (None, None, None)
        if not (type(part) is int and type(line) is int and isinstance(named, list) and 1 <= part <= len(sizes) and 1 <= line <= sizes[part - 1]):
            wrong.append(f"there is no line {one}")
            continue
        real = [number for number in named if type(number) is int and 1 <= number <= most]
        wrong += [f"part {part}, line {line}: there is no fact {number}" for number in named if number not in real]
        out[part, line] = sorted({*out.get((part, line), []), *real})   # without a real one, the line has no fact
    found = [Evidence(part=part, line=line, facts=numbers) for (part, line), numbers in sorted(out.items())]
    bare = [f"part {one.part}, line {one.line} has no fact" for one in found if not one.facts]
    trace.record_rule(Rule(name="named facts exist", needed=f"facts from 1 to {most}, lines of the set", found=f"{len(wrong)} that don't exist", passed=not wrong, problems=wrong))
    trace.record_rule(Rule(name="every line about the news has a fact", needed="a fact for each", found=f"{len(found) - len(bare)} of {len(found)} lines have one", passed=not bare, problems=bare))
    return found
