"""Turn a show's news into the day's stories, write them as an issue, and read a pick back."""
from __future__ import annotations

import datetime as dt
import json
import re

from . import llm, trace
from .episode import said
from .record import Rule
from .report import warning
from .settings import LANGUAGES, Show

STORIES = 8     # on the list
MAX_ITEMS = 6   # in one story
PITCH = ("why", "angle", "hook", "joke")
LABELS = {"why": "Why it's hot", "angle": "Comedy angle", "hook": "Hook", "joke": "Sample joke"}
WORDS = {"english": "en", "en": "en", "英文": "en", "英语": "en", "chinese": "zh", "zh": "zh", "mandarin": "zh", "中文": "zh", "汉语": "zh"}
ALL = ("all", "both", "bilingual", "双语")
ARTICLES = "the question holds the text of articles that are not this episode's"   # why it is not shown in the run's notes
SAMPLE = 60     # words of each item's text the model gets, to tell a repeat
REPEATS = """Find repeats
A daily comedy show makes one episode a day about one news story. Below are its last episodes and today's stories (JSON).
Say which of today's stories tell the same news again as one of the episodes.

The same news is the same event: the same match, launch, announcement, decision or report. It is still the same when another
outlet tells it, or when the story is only reactions to it, or analysis or a review of it.
It is NOT the same news when something new happened, even to the same club, person, company or product: the next match, a manager
sacked, a new price, a recall. The same subject alone is not the same news. When it is unclear, it is not a repeat: leave it out.

The last episodes:
{episodes}

Today's stories:
{stories}

Answer JSON: {{"same": [{{"n": <story number from 1>, "episode": <episode number from 1>}}]}}, or {{"same": []}} when no story is a repeat.
"""
DAY = r"\d{4}-\d{2}-\d{2}"


def made(show: Show, text: str) -> list[str]:
    """What the marker of each story already made says, from earlier pull requests. Only the show knows how to read it."""
    return [" ".join(found.split()) for found in re.findall(rf"<!--\s*{show.prefix}-story\s+([^>]*?)\s*-->", text, re.I)]


def _data(value: object) -> str:
    """JSON for a hidden comment: "--" would end it."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("--", "-" + chr(92) + "u002d")


def about(show: Show, day: dt.date, topic: dict, script: dict) -> str:
    """The hidden line that says what an episode told, for the next run to see when a story tells it again."""
    news = [_text(source.get("title")) for source in (topic.get("sources") or [])[:MAX_ITEMS]]
    data = {"title": _text(script.get("title")), "logline": _text(script.get("logline")), "news": news}
    return f"<!-- {show.prefix}-about {day.isoformat()} {_data(data)} -->"


def recent(show: Show, text: str, day: dt.date) -> list[dict]:
    """What the episodes of the day and the day before told, from earlier pull requests, each once. What can't be read is left out."""
    days, out = {day.isoformat(), (day - dt.timedelta(days=1)).isoformat()}, []
    for when, data in dict.fromkeys(re.findall(rf"<!-- {re.escape(show.prefix)}-about ({DAY}) (.*?) -->", text)):
        try:
            told = json.loads(data)
        except ValueError:
            continue
        if when not in days or not isinstance(told, dict) or not all(isinstance(told.get(key), str) for key in ("title", "logline")):
            continue
        news = told.get("news")
        if isinstance(news, list) and all(isinstance(one, str) for one in news):
            out.append({"day": when, "title": _text(told["title"]), "logline": _text(told["logline"]), "news": [_text(one) for one in news]})
    return out


def _text(value: object) -> str:
    return " ".join(str(value).split()) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""


def without_text(value: object) -> object:
    """The value without any article's text: it never leaves the run, and an issue edited by hand could hold some."""
    if isinstance(value, dict):
        return {key: without_text(item) for key, item in value.items() if key != "text"}
    return [without_text(item) for item in value] if isinstance(value, list) else value


def story(numbers: list[int], items: list[dict], title: str = "", pitch: dict | None = None) -> dict:
    """One story of the list, from its items' numbers (from 1)."""
    return {"items": numbers, "title": _text(title) or _text(items[numbers[0] - 1]["title"])} | {key: _text((pitch or {}).get(key)) for key in PITCH} | {
        "sources": [without_text(items[n - 1]) for n in numbers]}


def words(title: str, items: list[dict]) -> int:
    return len(" ".join([title, *(text for item in items for text in item["text"])]).split())


def _numbers(value: object, most: int) -> list[int]:
    """The item numbers the model gave that exist, each once."""
    out = []
    for n in value if isinstance(value, list) else []:
        try:
            number = int(n)
        except (TypeError, ValueError, OverflowError):
            continue
        if 1 <= number <= most and number not in out:
            out.append(number)
    return out


def _chosen(answer: object, items: list[dict], min_words: int) -> list[dict]:
    """The model's stories that hold up: known items, each in one story, with enough facts."""
    raw = answer.get("stories") if isinstance(answer, dict) else None
    out, used = [], set()
    for one in raw if isinstance(raw, list) else []:
        numbers = [n for n in _numbers(one.get("items"), len(items)) if n not in used][:MAX_ITEMS] if isinstance(one, dict) else []
        if not numbers:
            continue
        found = story(numbers, items, one.get("title"), one)
        have = words(found["title"], [items[n - 1] for n in numbers])
        enough = have >= min_words
        trace.record_rule(Rule(name="Enough facts", needed=f"{min_words} words", found=f"{found['title']}: {have} words", passed=enough, problems=[] if enough else ["left out of the list"]))
        if not enough:
            continue
        used.update(numbers)
        out.append(found)
    return out[:STORIES]


def suggest(show: Show, items: list[dict], made: list[str]) -> list[dict]:
    """The day's stories, best first: the model's choice, put in order, or replaced when there is none, by the show."""
    stories = []
    if items and llm.available():
        prompt = show.module("prompts").topics(items)
        with trace.span("Choose the stories", private=ARTICLES):
            try:
                stories = _chosen(llm.chat_json(prompt, show.text_model), items, show.min_words)
                if not stories:
                    warning(f"{show.name} topics", "the model chose no story with enough facts, so the list is made without it")
            except Exception as error:   # the service, not the show
                trace.failed(f"the model did not answer ({type(error).__name__})")
                warning(f"{show.name} topics", f"the model did not answer ({type(error).__name__}), so the list is made without it")
    return show.module("sources").arrange(stories, items, made)[:STORIES]


def _repeat_prompt(stories: list[dict], items: list[dict], episodes: list[dict]) -> str:
    def told(item: dict) -> dict:
        return {"title": item["title"], "sample": " ".join(" ".join(item["text"]).split()[:SAMPLE])}
    today = [{"n": n, "title": one["title"], "why": one["why"], "items": [told(items[i - 1]) for i in one["items"]]} for n, one in enumerate(stories, 1)]
    last = [{"episode": n} | one for n, one in enumerate(episodes, 1)]
    return REPEATS.format(episodes=json.dumps(last, ensure_ascii=False, indent=1), stories=json.dumps(today, ensure_ascii=False, indent=1))


def repeats_last(show: Show, stories: list[dict], items: list[dict], made: list[str], episodes: list[dict]) -> list[dict]:
    """The day's stories with those that tell a recent episode's news again at the end, marked with its title, so that the first one is new."""
    if not stories or not episodes or not llm.available():
        return stories
    with trace.span("Find repeats", private=ARTICLES):
        return _repeats_last(show, stories, items, made, episodes)


def _repeats_last(show: Show, stories: list[dict], items: list[dict], made: list[str], episodes: list[dict]) -> list[dict]:
    prompt = _repeat_prompt(stories, items, episodes)
    try:
        answer = llm.chat_json(prompt, show.text_model)
    except Exception as error:   # the service, not the show
        trace.failed(f"the model did not answer ({type(error).__name__})")
        warning(f"{show.name} repeats", f"the model did not answer ({type(error).__name__}), so a story may tell the last episode's news again")
        return stories
    same = answer.get("same") if isinstance(answer, dict) else None
    for one in same if isinstance(same, list) else []:
        n, episode = (one.get("n"), one.get("episode")) if isinstance(one, dict) else (None, None)
        if type(n) is int and type(episode) is int and 1 <= n <= len(stories) and 1 <= episode <= len(episodes):   # True is an int too
            stories[n - 1]["repeats"] = told = episodes[episode - 1]["title"]
            trace.record_rule(Rule(name="new news", needed="news that no recent episode told", found=f"{stories[n - 1]['title']}: told in {told!r}", passed=False, problems=["put at the end of the list"]))
    again, new = [one for one in stories if "repeats" in one], [one for one in stories if "repeats" not in one]
    if again and not new:
        warning(f"{show.name} repeats", "every story is the same news as the last episode; story 1 is still made")
    if not again or not new:
        return stories
    order = [one for one in show.module("sources").arrange(new, items, made) if one in new]   # the show's rules for the first story hold again
    return order + [one for one in new if one not in order] + again


def slug(text: str) -> str:
    """For a folder's name: at most 60 letters, cut at a word."""
    out = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (out if len(out) <= 60 else out[:61].rsplit("-", 1)[0][:60]) or "topic"


def language_name(show: Show, languages: tuple[str, ...]) -> str:
    return "All" if len(languages) > 1 else LANGUAGES[languages[0]]


def language(show: Show, word: str, default: tuple[str, ...]) -> tuple[str, ...]:
    """The languages for a switch's value. A word it doesn't know, or a language the show doesn't have, never stops the show."""
    low = word.strip().lower()
    if not low or len(show.languages) == 1:
        return default
    if low in ALL:
        return show.languages
    if WORDS.get(low) in show.languages:
        return (WORDS[low],)
    warning(f"{show.name} language", f"{word!r} is not a language of this show; using {language_name(show, default) if default else 'the one chosen for the day'}")
    return default


def title(topic: dict) -> str:
    return _text(topic.get("title")) or "no title"


def _below(one: dict) -> str:
    """The line of sources, for a show without its own."""
    def link(source: dict) -> str:
        title, url = re.sub(r"([\[\]<>])", r"\\\1", str(source.get("title", ""))), str(source.get("url") or "")
        return f"{source.get('source', '')}: " + (f"[{title}](<{url}>)" if url.startswith(("https://", "http://")) else title)
    return f"- **Sources:** {' · '.join(link(source) for source in one['sources'])}"


def markdown(show: Show, day: dt.date, stories: list[dict], languages: tuple[str, ...]) -> str:
    """The issue's text. Its last line holds the stories as data, without any article's text."""
    sources = show.module("sources")
    above, below = getattr(sources, "above", lambda one: ""), getattr(sources, "below", _below)
    out = [show.module("prompts").INTRO.strip().replace("{language}", language_name(show, languages)), ""]
    if stories and not any(one[key] for one in stories for key in PITCH):
        out += ["*This list was made without the model, so it has no jokes. Check that the secret `OLLAMA_API_KEY` works.*", ""]
    so = "it comes after new stories" if all("repeats" in one for one in stories) else "it is not made today"
    for n, one in enumerate(stories, 1):
        again = f"*The same news as the last episode, {said(one['repeats'])}, so {so}. Reply /pick {n} to make it anyway.*" if "repeats" in one else ""
        top, pitch, bottom = above(one), [f"- **{LABELS[key]}:** {one[key]}" for key in PITCH if one[key]], below(one)
        out += [f"### {n}. {one['title']}", "", *([again, ""] if again else []), *([top, ""] if top else []), *pitch, *([bottom] if bottom else []), ""]
    if not stories:
        out += ["*No story today: the news had nothing with enough facts, or could not be read.*", ""]
    data = {"date": day.isoformat(), "languages": list(languages), "topics": without_text(stories)}
    return "\n".join([*out, f"<!-- {show.prefix}-topics {day.isoformat()} {_data(data)} -->"])


def read_topics(show: Show, body: str) -> tuple[dt.date, tuple[str, ...], list[dict]]:
    """The day, its languages and its stories from an issue's text."""
    found = re.findall(rf"<!-- {show.prefix}-topics ({DAY}) (.*) -->", body)
    if not found:
        raise ValueError(f"this issue has no {show.name} topics data")
    day, data = found[-1]
    try:
        answer = json.loads(data)
    except ValueError as error:
        raise ValueError(f"this issue's {show.name} data is damaged: {error}") from error
    stories = answer.get("topics") if isinstance(answer, dict) else None
    if not isinstance(stories, list) or not all(isinstance(one, dict) for one in stories):
        raise ValueError(f"this issue's {show.name} data is damaged: it has no list of stories")
    listed = answer.get("languages")
    languages = tuple(item for item in show.languages if item in (listed if isinstance(listed, list) else [])) or show.languages
    return dt.date.fromisoformat(day), languages, stories


def parse_pick(show: Show, comment: str) -> tuple[int, tuple[str, ...], str]:
    """(number, languages, note) from "/pick 2 chinese focus on the price"; no languages when it names none."""
    found = re.match(r"\s*/pick\s+#?(\d+)(?:\s+(.*))?$", comment, re.S)
    if not found or int(found[1]) < 1:
        raise ValueError("write /pick <number>, for example /pick 2")
    note = " ".join((found[2] or "").split())
    first, _, rest = note.partition(" ")
    word = first.strip(":,.，：。").lower()
    languages = () if len(show.languages) == 1 else show.languages if word in ALL else (WORDS[word],) if WORDS.get(word) in show.languages else ()
    return int(found[1]), languages, (rest if languages else note)[:500].strip()


def pick(show: Show, body: str, number: int, languages: tuple[str, ...] = (), note: str = "") -> dict:
    """The picked story, as `write` reads it."""
    day, chosen, stories = read_topics(show, body)
    if not 1 <= number <= len(stories):
        raise ValueError(f"pick must be between 1 and {len(stories)}" if stories else "this issue has no story to pick")
    topic = without_text(stories[number - 1])
    return {"episode": f"{day.isoformat()}-{slug(_text(topic.get('title')))}", "day": day.isoformat(), "number": number, "languages": list(languages or chosen),
            "topic": topic} | ({"note": note} if note else {})
