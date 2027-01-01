"""A set's script: its shape, and the rules it must pass before anything is recorded. The cards and the last rule are the show's.

The book's idea: OPA (chapter 7), rules apart from the work they judge. The real tool keeps them in files of their own language, Rego; a program
sends it the facts of a case and gets a decision that can be kept and explained. Here the rules stay in Python, and `rules` gives the decision:
for each rule its name, what it needed, what it found, and whether that passed. `check` reads the same answers as a list of problems.
Left out: the language, the server that decides, and changing a rule without changing the code.
"""
from __future__ import annotations

import re
import unicodedata

from . import numbers, timing, trace   # as modules: Python has a "numbers" of its own
from .record import Rule
from .settings import HASHTAG, LANGUAGES, Show

MOODS = ("happy", "excited", "shock", "deadpan")
SEGMENTS, LINES, END_LINES, ADAPTED = (6, 9), (1, 4), (1, 3), (5, 16)
GAP = r"[\s'’&_-]*"   # what may stand between a hashtag's words in the news, but not the end of a sentence
HASHTAGS = 2   # of the story; YouTube shows three with a video, and the show has its own
NAME = re.compile(r"\b[A-Z][A-Za-z'’-]*\b")
COMMON = set("""I I'm I've I'd I'll A An And Are Aloud As At Back Be Because But Can Comment Did Do Does Even Every Everybody Everyone Folks For From Gentlemen God
Good Evening He Her Here Hey His House How However If In Is It It's Its Just Ladies Let Listen Look Ma'am Madam Maybe My Never No Nobody Not Nothing
Now Of Oh OK Okay On Once One Or Our Perhaps Please Right Rule Seriously She Sir So Some Somebody Someone Sorry Thank That That's The Their Then There
These They This Those To Tonight Two Wait We Welcome Well What When Where Which Who Why Will With Would Wow Yes You You're Your Monday Tuesday
Wednesday Thursday Friday Saturday Sunday January February March April May June July August September October November December Christmas Eve Day New
Year Santa Mr Mrs Ms""".split())   # words that open a sentence, or need no source


def _strings(value: object) -> list[str]:
    """Every text inside a value, however deep."""
    if isinstance(value, str):
        return [value]
    inside = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
    return [text for item in inside for text in _strings(item)]


def _dicts(value: object) -> list[tuple[int, dict]]:
    """(position from 1, item) for the items of a list that are objects."""
    return [(i, item) for i, item in enumerate(value, 1) if isinstance(item, dict)] if isinstance(value, list) else []


def texts(script: dict) -> list[tuple[str, str]]:
    """(where, text) for every text a viewer sees or hears."""
    parts = [(key, script.get(key)) for key in ("title", "logline", "end_card")]
    for i, segment in _dicts(script.get("segments")):
        parts.append((f"segment {i} hook", segment.get("hook")))
        card = segment.get("card")
        if isinstance(card, dict):
            parts += [(f"segment {i} card {key}", value) for key, value in card.items() if key != "type"]
        parts += [(f"segment {i} line {j} text", line.get("text")) for j, line in _dicts(segment.get("lines"))]
    return [(where, text) for where, value in parts for text in _strings(value)]


def _whole_numbers(value: object) -> set[int]:
    """The whole numbers on a card, such as a score."""
    if type(value) is int:
        return {value}
    inside = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
    return {number for item in inside for number in _whole_numbers(item)}


def width(text: str) -> int:
    """In letters: a Chinese character is as wide as two."""
    return len(text) + len(timing.CJK.findall(text))


def proof(show: Show, facts: object) -> list[str]:
    """What the news said: the only proof, never the pitch. The day after a title counts as its year, or its 12 and 21 would pass as facts."""
    sections = facts.get("sections") if isinstance(facts, dict) else None
    out = [re.sub(r"\((\d{4})-\d\d-\d\d\)$", r"(\1)", text) for _, section in _dicts(sections) for text in _strings([section.get("title"), section.get("lines")])]
    more = getattr(show.module("checks"), "proof", None)
    return out + (list(more(facts)) if more and isinstance(facts, dict) else [])


def _folded(text: str) -> str:
    """In small letters without accents: people search for Vinicius and Vinícius."""
    return "".join(letter for letter in unicodedata.normalize("NFKD", text) if not unicodedata.combining(letter)).casefold()


def hashtags(show: Show, wanted: object, facts: object) -> list[str]:
    """The first of the model's hashtags that the news has as whole words, then the show's own, without "#".
    Another one is only left out: a hashtag is no reason to refuse a set."""
    news, tags = _folded(" ".join(proof(show, facts))), {}
    for text in _strings(wanted):
        tag = "".join(word[0].upper() + word[1:] for word in re.findall(r"[^\W_]+", text))   # "Premier League" as PremierLeague
        if len(tags) < HASHTAGS and HASHTAG.fullmatch(tag) and re.search(rf"(?<!\w){GAP.join(map(re.escape, _folded(tag)))}(?!\w)", news):
            tags.setdefault(_folded(tag), tag)
    for tag in show.hashtags:
        tags.setdefault(_folded(tag), tag)
    return list(tags.values())


def _count(value: object, limits: tuple[int, int], where: str, what: str) -> list[str]:
    low, high = limits
    return [] if isinstance(value, list) and low <= len(value) <= high else [f"{where} must be a list of {low} to {high} {what}"]


def _text(value: object, where: str, limit: int | None = None) -> list[str]:
    if not isinstance(value, str) or not value.strip():
        return [f"{where} must be text"]
    return [f"{where} has {width(value)} letters; at most {limit}" + (f" ({limit // 2} Chinese characters)" if timing.CJK.search(value) else "")] if limit and width(value) > limit else []


def _field(value: object, spec: object, where: str) -> list[str]:
    """One field of a card against what the show's CARDS say of it."""
    if spec is int:
        return [] if type(value) is int else [f"{where} must be a whole number"]
    if isinstance(spec, int):
        return _text(value, where, spec)
    if isinstance(spec, tuple):
        low, high, limit = spec
        return _count(value, (low, high), where, "texts") + [
            problem for i, item in enumerate(value if isinstance(value, list) else [], 1) for problem in _text(item, f"{where} {i}", limit)]
    if not isinstance(value, dict):
        return [f"{where} must be an object with {', '.join(name for name in spec if not name.endswith('?'))}"]
    return [problem for name, inner in spec.items() if not name.endswith("?") or name[:-1] in value
            for problem in _field(value.get(name.rstrip("?")), inner, f"{where} {name.rstrip('?')}")]


def _card(card: object, cards: dict, where: str) -> list[str]:
    if not isinstance(card, dict):
        return [f"{where} must be an object"]
    kind = card.get("type")
    if not isinstance(kind, str) or kind not in cards:
        return [f"{where} type must be one of {', '.join(cards)}"]
    return _field(card, cards[kind], where)


def _line(line: object, where: str) -> list[str]:
    if not isinstance(line, dict):
        return [f"{where} must be an object"]
    problems = _text(line.get("text"), f"{where} text")
    if not isinstance(line.get("mood"), str) or line["mood"] not in MOODS:
        problems.append(f"{where} mood must be one of {', '.join(MOODS)}")
    if "direction" in line:
        problems += _text(line["direction"], f"{where} direction")
    if "beat" in line:
        beat = line["beat"]
        if not isinstance(beat, str):
            problems.append(f"{where} beat must be words, not a number")
        elif not any(word in beat.casefold() for word in timing.BEATS):
            problems.append(f"{where} beat must contain one of {', '.join(timing.BEATS)}")
    return problems


def _segment(segment: object, cards: dict, hook: int, where: str) -> list[str]:
    if not isinstance(segment, dict):
        return [f"{where} must be an object"]
    lines = segment.get("lines")
    problems = _text(segment.get("name"), f"{where} name") + _text(segment.get("hook"), f"{where} hook", hook)
    problems += _card(segment.get("card"), cards, f"{where} card") + _count(lines, LINES, f"{where} lines", "lines")
    return problems + [problem for j, line in enumerate(lines if isinstance(lines, list) else [], 1) for problem in _line(line, f"{where} line {j}")]


def calendars(script: dict) -> list[int]:
    """The segments, from 1, whose card is a page of the calendar."""
    return [i for i, segment in _dicts(script.get("segments")) if isinstance(segment.get("card"), dict) and segment["card"].get("type") == "calendar"]


def _calendar(script: dict) -> list[str]:
    """A set may have one page of the calendar, just before the closing question. Without one it is as good."""
    pages = calendars(script)
    if len(pages) > 1:
        return ["a set has one calendar at most"]
    return [f"segment {i}: the calendar belongs in the last segment but one" for i in pages if i != len(script["segments"]) - 1]


def _shape(script: dict, cards: dict, hook: int) -> list[str]:
    end, segments = script.get("end_card"), script.get("segments")
    problems = _text(script.get("title"), "title") + _text(script.get("logline"), "logline") + _count(end, END_LINES, "end_card", "lines")
    problems += [problem for i, text in enumerate(end if isinstance(end, list) else [], 1) for problem in _text(text, f"end_card line {i}")]
    problems += _count(segments, SEGMENTS, "segments", "segments") + _calendar(script)
    return problems + [problem for i, segment in enumerate(segments if isinstance(segments, list) else [], 1) for problem in _segment(segment, cards, hook, f"segment {i}")]


def _seconds(script: dict) -> float | None:
    """How long the set runs. None when its lines can't be timed: the shape says why."""
    try:
        return timing.length(script)
    except (AttributeError, TypeError, ValueError):
        return None


def _length(seconds: float | None, limits: tuple[int, int], chinese: bool) -> list[str]:
    low, high = limits
    if seconds is None or low <= seconds <= high:
        return []
    away = abs((low + high) / 2 - seconds) * (timing.CHARS_PER_SECOND if chinese else timing.WORDS_PER_SECOND)
    return [f"the set runs about {seconds:.0f} seconds; it must run {low} to {high}: "
            f"{'add' if seconds < low else 'cut'} about {max(10, round(away, -1)):.0f} {'Chinese characters' if chinese else 'words'}"]


def _language(script: dict, seen: list[tuple[str, str]], said: str, chinese: bool) -> list[str]:
    """Is the set in its language, and are a Chinese set's names in the facts?"""
    problems = []
    for where, text in seen:
        found = len(timing.CJK.findall(text))
        if not chinese:
            problems += [f"{where} must be in English"] if found else []
        elif " card " not in where and (not found or " line " in where and found < len(re.findall(r"[A-Za-z]", text))):   # a card may be only numbers and names
            problems.append(f"{where} must be in Chinese")
    if chinese:
        listed = script.get("names")
        if not isinstance(listed, list) or not listed:
            problems.append('names must list every person, company and team in the set, as {"en", "zh"}')
        for name in listed if isinstance(listed, list) else []:
            if not isinstance(name, dict) or not all(isinstance(name.get(key), str) and name[key].strip() for key in ("en", "zh")):
                problems.append('names: each entry needs "en" and "zh"')
            elif name["en"].lower().replace("’", "'") not in said:
                problems.append(f"names: {name['en']!r} is not in the facts; spell it as the facts do, or leave it out")
    if script.get("adapted_from"):
        notes = script.get("adaptation")
        if _count(notes, ADAPTED, "", "") or not all(isinstance(note, dict) and all(isinstance(note.get(key), str) and note[key] for key in ("en", "zh", "why")) for note in notes):
            problems.append(f'adaptation must be a list of {ADAPTED[0]} to {ADAPTED[1]} {{"en", "zh", "why"}} entries')
    return problems


def _rule(name: str, needed: str, found: str, problems: list[str]) -> Rule:
    return Rule.model_construct(name=name, needed=needed, found=found, passed=not problems, problems=problems)   # checked when it is saved


def _news(show: Show, facts: object) -> str:
    """What the news said, as one text to look names up in."""
    return " ".join(proof(show, facts)).lower().replace("’", "'")


def rules(show: Show, script: dict, facts: object, language: str) -> list[Rule]:
    """Every rule of a set, in this order, each with what it needed, what it found and its problems in the words the model gets."""
    checks, chinese, (low, high) = show.module("checks"), language == "zh", show.seconds
    known_texts, seen, seconds = proof(show, facts), texts(script), _seconds(script)
    known = {number for text in known_texts for number in numbers.numbers(text)}
    shape = _shape(script, checks.CARDS, checks.HOOK)
    invented = [(where, number) for where, text in seen for number in numbers.invented(text, known)]
    invented += [(f"segment {i} card", number) for i, segment in _dicts(script.get("segments")) for number in sorted(_whole_numbers(segment.get("card")) - known - numbers.FREE)]
    own = [] if shape else list(checks.problems(script, facts, language))   # the show's own rules may count on the shape
    last = _rule("the show's own", "what only this show asks of a set", f"{len(own)} problem(s)", own)
    if shape:
        last.found, last.passed = "not asked, because the shape is not right", False
    return [
        _rule("facts", "something to check the set against", f"{len(known_texts)} texts", [] if known_texts else ["there are no facts to check the script against"]),
        _rule("shape", f"a title, a logline, an end card and {SEGMENTS[0]} to {SEGMENTS[1]} segments, each with a hook, a card and lines", f"{len(_dicts(script.get('segments')))} segments", shape),
        _rule("length", f"{low} to {high} seconds", "lines that can't be timed" if seconds is None else f"{seconds:.0f} seconds", _length(seconds, show.seconds, chinese)),
        _rule("language", LANGUAGES.get(language, str(language)), f"{sum(bool(timing.CJK.search(text)) for _, text in seen)} of {len(seen)} texts have Chinese characters", _language(script, seen, _news(show, facts), chinese)),
        _rule("numbers", "no number that is not in the facts", ", ".join(dict.fromkeys(str(number) for _, number in invented)) or "none", [f"{where}: number {number} is not in the facts" for where, number in invented]),
        last]


def check(show: Show, script: object, facts: object, language: str) -> tuple[list[str], list[str]]:
    """(problems the model must fix, names for a person to read)."""
    if not isinstance(script, dict):
        return ["script must be an object"], []
    asked = rules(show, script, facts, language)
    trace.record_rules(asked)
    return [problem for rule in asked for problem in rule.problems], _names(show, script, _news(show, facts), language)


def _names(show: Show, script: dict, said: str, language: str) -> list[str]:
    """The names in a set that a person should read, because nothing says they are right."""
    if language == "zh":   # no capitals to go by
        return [f"{name.get('zh')} = {name.get('en')}" for _, name in _dicts(script.get("names"))]
    seen = texts(script)
    found = [re.sub(r"'s$|'$", "", word.replace("’", "'")) for _, text in seen if not text.isupper() for word in NAME.findall(text)]   # in a shout every word has capitals
    plain = COMMON | set(f"{show.name} {show.host}".split()) | {word.capitalize() for _, text in seen for word in re.findall(r"\b[a-z]+\b", text)} \
        | {word.capitalize() for word in numbers.WORDS}
    return [word for word in dict.fromkeys(found) if word not in plain and word.split("-")[0].lower() not in numbers.WORDS and not re.search(rf"\b{re.escape(word.lower())}\b", said)]


def _only(value: object, keys: tuple[str, ...], optional: tuple[str, ...] = ()) -> object:
    if not isinstance(value, dict):
        return value
    return {key: _as_text(value[key]) for key in keys if key in value} | {key: _as_text(value[key]) for key in optional if value.get(key) not in (None, "")}


def _as_text(value: object) -> object:
    """A number the model wrote where a text belongs: a club can be called 1860."""
    return str(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value


def _tidy_field(value: object, spec: object) -> object:
    if spec is int:
        return int(value) if isinstance(value, str) and re.fullmatch(r"\s*[0-9]{1,9}\s*", value) else value
    if isinstance(spec, tuple):
        return [_as_text(item) for item in value] if isinstance(value, list) else value
    if not isinstance(spec, dict):
        return _as_text(value)
    if not isinstance(value, dict):
        return value
    out = {}
    for name, inner in spec.items():
        key = name.rstrip("?")
        if key in value and not (name.endswith("?") and value[key] in (None, "")):
            out[key] = _tidy_field(value[key], inner)
    return out


def tidy(answer: object, cards: dict) -> dict:
    """The model's answer with only the fields a script has, without empty optional ones. What is wrong is left for `check`."""
    if not isinstance(answer, dict):
        return {}
    script = _only(answer, ("title", "logline"))
    script |= {key: answer[key] for key in ("end_card", "segments") if key in answer} | {key: answer[key] for key in ("names", "adaptation", "hashtags") if answer.get(key)}
    if isinstance(script.get("segments"), list):
        script["segments"] = [_only(segment, ("name", "hook", "card", "lines")) for segment in script["segments"]]
        for _, segment in _dicts(script["segments"]):
            card = segment.get("card")
            if isinstance(card, dict) and isinstance(card.get("type"), str):
                segment["card"] = {"type": card["type"]} | _tidy_field(card, cards.get(card["type"], {}))
            if isinstance(segment.get("lines"), list):   # a "speech" length here would fool the clock, and nothing checks a "say"
                segment["lines"] = [_only(line, ("text", "mood"), ("direction", "beat")) for line in segment["lines"]]
                for _, line in _dicts(segment["lines"]):
                    if isinstance(line.get("beat"), str):
                        line["beat"] = line["beat"].lower()   # the sounds are looked up in lower case
    return script
