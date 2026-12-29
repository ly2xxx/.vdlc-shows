"""A show's settings: the show.toml in its folder, and the variables a repository may set for it."""
from __future__ import annotations

import hashlib
import importlib
import os
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType

from . import words

DEFAULT_MODEL = "deepseek-v4.1-flash:cloud"
LANGUAGES = {"en": "English", "zh": "Chinese"}
KEYS = ("name", "host", "prefix", "languages", "seconds", "voices", "model", "min_words", "hashtags", "short", "aloud", "book", "under")
OPTIONAL = ("model", "min_words", "hashtags", "short", "aloud", "book", "under")
SHORT = (15, 180)   # seconds: YouTube shows an upright video of up to three minutes as a Short
ALOUD = {"letters": list, "said": dict, "capitals": list, "readings": dict}   # words the voice gets wrong, and how it should read them
BOOK = {"intro": list, "notes": dict, "words": dict}   # what a script book says about the show, for each language
HASHTAG = re.compile(r"(?=.*[^\W\d_])[^\W_]{2,30}")   # letters and digits, not digits alone
PREFIX = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")


class SettingsError(ValueError):
    """What is wrong with a show's folder, all of it at once."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Show:
    folder: Path
    name: str
    host: str
    prefix: str
    languages: tuple[str, ...]   # the show's main one first
    seconds: tuple[int, int]     # the shortest and the longest set
    voices: dict[str, str]
    model: str = DEFAULT_MODEL
    min_words: int = 0           # the fewest words of news a story needs
    hashtags: tuple[str, ...] = ()   # the show's own, after the story's, without "#"
    short: int = 0               # the longest Short in seconds; 0: the show makes none
    aloud: dict = field(default_factory=dict)   # words the voice gets wrong: any of ALOUD
    book: dict = field(default_factory=dict)    # for each language, what its script book says: any of BOOK
    under: tuple[str, ...] = ()  # lines that a new YouTube description puts before its sources

    def variable(self, setting: str) -> str:
        """The name of a variable for this show, such as MY_SHOW_MODEL for the prefix my-show."""
        return f"{self.prefix.replace('-', '_')}_{setting}".upper()

    def env(self, setting: str, default: str = "") -> str:
        """That variable's value. An empty one counts as not set."""
        return os.environ.get(self.variable(setting), "").strip() or default

    @property
    def text_model(self) -> str:
        return self.env("MODEL", self.model)

    def voice(self, language: str) -> str:
        return self.env("VOICE" if language == self.languages[0] else f"VOICE_{language}", self.voices[language])

    def module(self, name: str) -> ModuleType:
        """The show's own <name>.py. The folder is a package under a name of its own, so its files can import each other and two shows never mix."""
        if not (self.folder / f"{name}.py").is_file():
            raise SettingsError([f"{name}.py is missing"])
        package = f"vdlc_show_{hashlib.sha256(str(self.folder).encode()).hexdigest()[:12]}"
        if package not in sys.modules:
            parent = ModuleType(package)
            parent.__path__ = [str(self.folder)]
            sys.modules[package] = parent
        importlib.invalidate_caches()
        return importlib.import_module(f"{package}.{name}")


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _aloud(table: object) -> list[str]:
    if not isinstance(table, dict):
        return ["aloud must be a table"]
    problems = [f"aloud.{key} is not a setting" for key in table if key not in ALOUD]
    for key, kind in ALOUD.items():
        value = table.get(key, kind())
        if not isinstance(value, kind) or not all(_is_text(item) for item in (value.values() if kind is dict and isinstance(value, dict) else value)):
            problems.append(f"aloud.{key} must be a {'table' if kind is dict else 'list'} of texts")
        elif key == "readings":
            problems += [f"aloud.readings.{word} must have one syllable with its tone for each character, such as dian3 qiu2"
                         for word, sounds in value.items() if not re.fullmatch(r"[a-z]+[1-5]( [a-z]+[1-5])*", sounds) or len(sounds.split()) != len(word)]
    return problems


def _book(table: object) -> list[str]:
    if not isinstance(table, dict):
        return ["book must be a table"]
    problems = []
    for language, says in table.items():
        where = f"book.{language}"
        if language not in words.WORDS:
            problems.append(f"{where} must be one of {', '.join(words.WORDS)}")
            continue
        if not isinstance(says, dict):
            problems.append(f"{where} must be a table")
            continue
        problems += [f"{where}.{key} is not a setting" for key in says if key not in BOOK]
        for key, kind in BOOK.items():
            value = says.get(key, kind())
            texts = value.values() if isinstance(value, dict) else value
            if not isinstance(value, kind) or not all(isinstance(item, str) if key == "words" else _is_text(item) for item in texts):
                problems.append(f"{where}.{key} must be a {'table' if kind is dict else 'list'} of texts")
                continue
            problems += [f"{where}.{key}: {{{place}}} is not something the book can fill in" for item in texts for place in words.places(item)]
            if key == "words":
                problems += [f"{where}.words.{word} is not one of the book's words" for word in value if word not in words.WORDS[language]]
    return problems


def _problems(data: dict) -> list[str]:
    problems = [f"{key} is not a setting" for key in data if key not in KEYS]
    problems += [f"{key} is missing" for key in KEYS if key not in data and key not in OPTIONAL]
    for key in ("name", "host", "model"):
        if key in data and not _is_text(data[key]):
            problems.append(f"{key} must be text that isn't empty")
    if "prefix" in data and not (isinstance(data["prefix"], str) and PREFIX.fullmatch(data["prefix"])):
        problems.append("prefix must be small letters, digits and single hyphens, such as my-show")
    languages = data.get("languages")
    known = isinstance(languages, list) and bool(languages) and all(isinstance(item, str) and item in LANGUAGES for item in languages) and len(set(languages)) == len(languages)
    if "languages" in data and not known:
        problems.append("languages must be en, zh or both, each once")
    seconds = data.get("seconds")
    if "seconds" in data and not (isinstance(seconds, list) and len(seconds) == 2 and all(type(item) is int for item in seconds) and 0 < seconds[0] < seconds[1]):
        problems.append("seconds must be the shortest and the longest set, two rising whole numbers")
    if "min_words" in data and not (type(data["min_words"]) is int and data["min_words"] >= 0):
        problems.append("min_words must be a whole number, 0 or more")
    if "hashtags" in data and not (isinstance(data["hashtags"], list) and all(isinstance(tag, str) and HASHTAG.fullmatch(tag) for tag in data["hashtags"])):
        problems.append('hashtags must be a list of single words of letters and digits, without "#"')
    if "under" in data and not (isinstance(data["under"], list) and all(_is_text(line) for line in data["under"])):
        problems.append("under must be a list of texts that aren't empty")
    if "short" in data and not (type(data["short"]) is int and SHORT[0] <= data["short"] <= SHORT[1]):
        problems.append(f"short must be a whole number of seconds from {SHORT[0]} to {SHORT[1]}")
    if "aloud" in data:
        problems += _aloud(data["aloud"])
    if "book" in data:
        problems += _book(data["book"])
    voices = data.get("voices")
    if "voices" in data and not isinstance(voices, dict):
        problems.append("voices must be a table")
    elif "voices" in data:
        problems += [f"voices.{key} must be text that isn't empty" for key, value in voices.items() if not _is_text(value)]
        if known:
            problems += [f"voices.{key} is missing" for key in languages if key not in voices]
            problems += [f"voices.{key} is not one of the show's languages" for key in voices if key not in languages]
    return problems


def load(folder: Path | str) -> Show:
    folder = Path(folder).resolve()
    try:
        data = tomllib.loads((folder / "show.toml").read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SettingsError(["show.toml is missing"]) from None
    except (OSError, ValueError) as error:   # not readable, not UTF-8 or not TOML
        raise SettingsError([f"show.toml can't be read: {error}"]) from error
    problems = _problems(data)
    if problems:
        raise SettingsError(problems)
    return Show(folder=folder, name=" ".join(data["name"].split()), host=" ".join(data["host"].split()), prefix=data["prefix"], languages=tuple(data["languages"]),
                seconds=tuple(data["seconds"]), voices={key: value.strip() for key, value in data["voices"].items()}, model=data.get("model", DEFAULT_MODEL).strip(),
                min_words=data.get("min_words", 0), hashtags=tuple(data.get("hashtags", ())), short=data.get("short", 0), aloud=data.get("aloud", {}), book=data.get("book", {}), under=tuple(data.get("under", ())))
