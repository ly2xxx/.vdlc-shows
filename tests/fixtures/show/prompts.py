"""Pip's character, and what the model is asked."""
import json

INTRO = """Today's stories for **Test Night**, best first. Language: {language}.

**For another story, reply to this issue with `/pick <number>`.**"""


def topics(items):
    news = [{"n": n, "title": item["title"], "text": item["text"]} for n, item in enumerate(items, 1)]
    return "Pick stories for Test Night, with Pip.\n" + json.dumps(news, ensure_ascii=False)


def script(facts, language, source):
    parts = [f"Write Pip's set. Language: {language}.", json.dumps(facts, ensure_ascii=False)]
    if facts["story"].get("note"):
        parts.append(f"The producer asks: {facts['story']['note']}")
    if source:
        parts.append("Adapt this set, never translate it:\n" + json.dumps(source, ensure_ascii=False))
    return "\n\n".join(parts)
