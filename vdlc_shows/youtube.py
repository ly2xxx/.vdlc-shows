"""Publish an episode's video on the show's YouTube channel, with its title, sources and cover.

Environment: YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET and YOUTUBE_TOKEN, a refresh token made while the show's own channel was chosen.
None is ever printed, and neither is the name of a channel that isn't the show's. A video is private until someone asks for it to be public;
its first comment, with the end card's question and the sources, comes then, because a private video takes no comments. The video carries the episode's name as a tag,
so asking again finds it instead of posting it twice, unless it is filmed again: YouTube can't replace a video, so that makes a new one.
A new episode takes its Short along, always private: only "/publish short public" makes that public. The Short is found by a tag of its own.

The requests are those of https://developers.google.com/youtube/data/reference/rest/v3
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .episode import said
from .settings import HASHTAG, Show

KEYS = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_TOKEN")
API, UPLOAD, TOKEN = "https://youtube.googleapis.com/youtube/v3/", "https://youtube.googleapis.com/upload/youtube/v3/", "https://oauth2.googleapis.com/token"
COMEDY = "23"   # YouTube's category
TITLE, DESCRIPTION = 100, 5000   # YouTube's longest
MADE_WITH = "Cartoon comedy. The script and the voice are made with AI."
TRIES, WAIT = 4, 5   # seconds, longer after each try
HINTS = {
    "invalid_grant": "the channel's key has expired or was cancelled: make a new refresh token and save it again",
    "invalid_client": "the client ID or the client secret is wrong",
    "unauthorized_client": "the refresh token was made with another client ID than YOUTUBE_CLIENT_ID: make it again with your own (in the OAuth Playground: the gear, Use your own OAuth credentials)",
    "accessNotConfigured": "turn on the YouTube Data API v3 in the Google project",
    "insufficientPermissions": "the key may not do this: make it again with the scope youtube.force-ssl",
    "uploadLimitExceeded": "the channel has reached its uploads for today: try again tomorrow",
    "quotaExceeded": "the Google project has used up its requests for today: try again tomorrow",
    "youtubeSignupRequired": "the key's account has no YouTube channel",
}


class YouTubeError(ValueError):
    """What YouTube refused, by its own short reason: its longer words can repeat a secret."""

    def __init__(self, what: str, reason: str = ""):
        super().__init__(f"{what}: {HINTS.get(reason) or reason or 'no answer'}")
        self.reason = reason


def _open(request: urllib.request.Request):
    return urllib.request.urlopen(request, timeout=300)


def _reason(error: urllib.error.HTTPError) -> str:
    try:
        problem = json.loads(error.read())["error"]
        reason = problem if isinstance(problem, str) else problem["errors"][0]["reason"]
    except (OSError, ValueError, LookupError, TypeError):
        reason = ""
    return reason if isinstance(reason, str) and re.fullmatch(r"\w{1,60}", reason) else f"HTTP {error.code}"


def _send(what: str, request: urllib.request.Request, again: bool = True) -> tuple[bytes, dict]:
    """The answer and its headers. A server that is down is asked again, unless that could do the thing twice."""
    for n in range(1, TRIES + 1):
        last = n == TRIES or not again
        try:
            with _open(request) as answer:
                return answer.read(), answer.headers
        except urllib.error.HTTPError as error:
            if error.code < 500 or last:
                raise YouTubeError(what, _reason(error)) from None
        except OSError as error:
            if last:
                raise YouTubeError(what, type(error).__name__) from None
        time.sleep(WAIT * n)
    raise AssertionError("unreachable")


@dataclass
class YouTube:
    token: str

    @classmethod
    def sign_in(cls) -> YouTube:
        client, secret, refresh = (os.environ.get(name, "").strip() for name in KEYS)
        if missing := [name for name, value in zip(KEYS, (client, secret, refresh)) if not value]:
            raise ValueError(f"{', '.join(missing)} not set")
        form = {"client_id": client, "client_secret": secret, "refresh_token": refresh, "grant_type": "refresh_token"}
        answer, _ = _send("Google refused the sign-in", urllib.request.Request(TOKEN, urllib.parse.urlencode(form).encode()))
        return cls(json.loads(answer)["access_token"])

    def request(self, address: str, query: dict, method: str = "GET", body: bytes | None = None, **headers: str) -> urllib.request.Request:
        return urllib.request.Request(f"{address}?{urllib.parse.urlencode(query)}", body, {"Authorization": f"Bearer {self.token}"} | {key.replace("_", "-"): value for key, value in headers.items()},
                                      method=method)

    def get(self, what: str, path: str, **query: object) -> list[dict]:
        return json.loads(_send(what, self.request(API + path, query))[0]).get("items", [])

    def put(self, what: str, path: str, part: str, body: dict, method: str = "POST", again: bool = False) -> dict:
        return json.loads(_send(what, self.request(API + path, {"part": part}, method, json.dumps(body).encode(), Content_Type="application/json"), again)[0])

    def channel(self, show: Show) -> tuple[str, str]:
        """The key's channel and its list of uploads, once it is sure that it is the show's."""
        found = self.get("YouTube didn't say whose key this is", "channels", part="snippet,contentDetails", mine="true")
        if not found:
            raise YouTubeError("YouTube found no channel", "youtubeSignupRequired")
        one, wanted = found[0], show.env("YOUTUBE_CHANNEL")
        plain = [re.sub(r"[\W_]", "", text).casefold() for text in (show.name, one["snippet"]["title"])]
        if one["id"] != wanted if wanted else plain[0] not in plain[1]:
            raise ValueError(f"the key belongs to another channel than {show.name}'s, so nothing was posted. Make the refresh token again and choose the {show.name} channel, or set the "
                             f"variable {show.variable('YOUTUBE_CHANNEL')} to the channel's ID if it has another name")
        return one["id"], one["contentDetails"]["relatedPlaylists"]["uploads"]

    def find(self, uploads: str, *marks: str) -> list[dict | None]:
        """For each mark, its video among the channel's last 100, private ones too."""
        what, found, more = "YouTube didn't list the channel's videos", {}, {}
        for _ in range(2):   # 50 is the most in one answer
            try:
                answer = json.loads(_send(what, self.request(API + "playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": 50} | more))[0])
            except YouTubeError as error:
                if error.reason != "playlistNotFound":   # so it is for a channel that has no video yet
                    raise
                break
            ids = [item["contentDetails"]["videoId"] for item in answer.get("items", [])]
            for video in self.get(what, "videos", part="snippet,status", id=",".join(ids)) if ids else []:
                if video["status"].get("uploadStatus") not in ("failed", "deleted"):
                    for mark in marks:
                        if mark in video["snippet"].get("tags", ()):
                            found.setdefault(mark, video)
            if len(found) == len(marks) or not answer.get("nextPageToken"):
                break
            more = {"pageToken": answer["nextPageToken"]}
        return [found.get(mark) for mark in marks]

    def upload(self, video: Path, about: dict) -> str:
        """Send the file, going on from where it stopped when the connection breaks. Gives the video's ID."""
        what, content = "YouTube didn't take the video", video.read_bytes()
        size, reason = len(content), ""
        begin = self.request(UPLOAD + "videos", {"uploadType": "resumable", "part": ",".join(about)}, "POST", json.dumps(about).encode(), Content_Type="application/json; charset=UTF-8",
                             X_Upload_Content_Type="video/mp4", X_Upload_Content_Length=str(size))
        address = _send(what, begin)[1]["Location"]

        def put(start: int | None) -> tuple[int, str, str]:
            """Send from that byte on, or with None only ask how much arrived. The code, what arrived, and the video's ID or the reason."""
            body, span = (b"", "*") if start is None else (content[start:], f"{start}-{size - 1}")
            try:
                with _open(urllib.request.Request(address, body, {"Authorization": f"Bearer {self.token}", "Content-Type": "video/mp4", "Content-Range": f"bytes {span}/{size}"}, method="PUT")) as answer:
                    return 200, "", json.loads(answer.read())["id"]
            except urllib.error.HTTPError as error:
                return error.code, error.headers.get("Range") or "", _reason(error)

        for n in range(TRIES):
            time.sleep(WAIT * n)
            try:
                code, arrived, answer = put(None) if n else put(0)
                if n and code == 308:   # not all of it is there
                    code, arrived, answer = put(int(arrived.split("-")[1]) + 1 if "-" in arrived else 0)
            except OSError as error:
                reason = type(error).__name__
                continue
            if code == 200:
                return answer
            reason = answer
            if code < 500 and code != 308:
                break
        raise YouTubeError(what, reason)

    def cover(self, video: str, picture: bytes) -> None:
        _send("YouTube didn't take the cover", self.request(UPLOAD + "thumbnails/set", {"videoId": video}, "POST", picture, Content_Type="image/jpeg"))

    def change(self, video: dict, title: str, public: bool) -> None:
        """Another title, or public. YouTube clears what an update leaves out, so all of it goes back."""
        body: dict = {"id": video["id"]}
        if title:
            kept = ("description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage")
            body["snippet"] = {key: video["snippet"][key] for key in kept if key in video["snippet"]} | {"title": title}
        if public:
            kept = ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids")
            body["status"] = {key: video["status"][key] for key in kept if key in video["status"]} | {"privacyStatus": "public"}
        self.put("YouTube didn't change the video", "videos", ",".join(key for key in body if key != "id"), body, "PUT", again=True)

    def comment(self, video: str, channel: str, text: str) -> None:
        """The channel's own first comment, once. A video that has just become public may take a moment to accept one."""
        for n in range(1, TRIES + 1):
            try:
                threads = self.get("YouTube didn't list the comments", "commentThreads", part="snippet", videoId=video, maxResults=100)
                if not any(one["snippet"]["topLevelComment"]["snippet"].get("authorChannelId", {}).get("value") == channel for one in threads):
                    self.put("YouTube didn't take the comment", "commentThreads", "snippet", {"snippet": {"videoId": video, "topLevelComment": {"snippet": {"textOriginal": text}}}})
                return
            except YouTubeError as error:
                if n == TRIES or error.reason not in ("forbidden", "videoNotFound", "commentsDisabled"):
                    raise
            time.sleep(WAIT * n)


# ---------------------------------------------------------------- the words

WISHES = ("short", "public", "refilm")
_SENTENCE_PUNCTUATION = ".,;:!?"


@dataclass
class Asked:
    """What a person wants posted, and how."""
    short: bool = False    # only the Short, and not the episode's video
    public: bool = False
    refilm: bool = False
    title: str = ""        # another one than the script's


def _without_sentence_punctuation(word: str) -> str:
    """A command word as if nothing came after it: "public." is "public". Any other word stays as it is."""
    lower = word.lower()
    for command in ("/publish", *WISHES):
        if lower.startswith(command):
            rest = word[len(command):]
            if rest and all(mark in _SENTENCE_PUNCTUATION for mark in rest):
                return word[:len(command)]
    return word


def asked(comment: str) -> Asked:
    """"/publish", then any of "short", "public" and "refilm", then a title, all optional. The workflow reads the first ones in the same way."""
    words = (comment.strip().splitlines() or [""])[0].split()
    if not words or _without_sentence_punctuation(words[0]) != "/publish":
        raise ValueError('the reply must begin with "/publish" or "/publish public"')
    words, wishes = words[1:], {}
    while words and (wish := _without_sentence_punctuation(words[0]).casefold()) in WISHES and wish not in wishes:
        wishes[wish] = True
        words.pop(0)
    return Asked(**wishes, title=" ".join(words))


def _plain(text: object) -> str:
    return " ".join(str(text).split()).replace("<", "‹").replace(">", "›")   # YouTube refuses < and >


def title(show: Show, script: dict, own: str = "", short: bool = False) -> str:
    end, text = f" | {show.name}{' #Shorts' if short else ''}", _plain(own or script["title"])
    if len(text + end) > TITLE:
        text = text[:TITLE - len(end) - 1].rstrip() + "…"
    return text + end


def sources(facts: dict) -> str:
    """Each article that the facts come from, with its address. Empty when none has one."""
    listed = [(_plain(one.get("title") or ""), str(one.get("url") or "")) for one in facts.get("sources") or ()]
    return "\n".join(line for text, url in listed if re.fullmatch(r"https?://[^\s<>]+", url) for line in (text, url) if line)


def _question(script: dict) -> str:
    """What the end card asks: its first two lines."""
    return " ".join(_plain(line) for line in script["end_card"][:2])


def description(script: dict, facts: dict, short: bool = False, under: tuple[str, ...] = ()) -> str:
    """`under` has the show's own lines, which go right before the sources."""
    found = sources(facts)
    tags = " ".join(f"#{tag}" for tag in map(str, script.get("hashtags") or ()) if HASHTAG.fullmatch(tag))
    parts = [_plain(script["logline"]), _question(script), "\n".join(map(_plain, under)), f"Sources:\n{found}" if found else "", MADE_WITH, tags]
    if short:
        parts[0] += f"\n\nThe full show is on this channel: {_plain(script['title'])}"
    while len(text := "\n\n".join(filter(None, parts))) > DESCRIPTION and "\n" in parts[3]:
        parts[3] = parts[3].rsplit("\n", 2)[0]   # without its last source
    return text


def _film(show: Show, folder: Path, short: bool = False) -> Path:
    from . import film, voice
    voice.record(show, folder)
    return film.make_short(show, folder)[0] if short else film.make(show, folder)


def _picture(show: Show, folder: Path, script: dict, new: bool) -> bytes:
    """The episode's cover. Older episodes have none, and a new film needs a new one, as in the script book."""
    if not new and (folder / "cover.jpg").is_file():
        return (folder / "cover.jpg").read_bytes()
    from . import book, timing
    timing.apply_timing(folder, script)
    return book.jpeg(book.cover(show.module("stage").Show(script)))


def _is_file(video: Path | None) -> Path | None:
    if video and not (video.is_file() and video.stat().st_size):
        raise ValueError(f"there is no video {video.name}")
    return video


def publish(show: Show, folder: Path, video: Path | None, want: Asked | None = None, short: Path | None = None) -> str:
    """Post the episode or its Short, or change the one that is there. Without its file, or to refilm, it is filmed now. `video` and `short` are the files that
    the episode's run made. The Short of a new episode goes along, private. Gives what was done, in Markdown."""
    want = want or Asked()
    script, facts = (json.loads((folder / name).read_text(encoding="utf-8")) for name in ("script.json", "facts.json"))
    if script.get("lang", show.languages[0]) != "en":
        raise ValueError("only English episodes are posted")
    if want.short and not show.short:
        raise ValueError(f"{show.name} makes no Shorts: its show.toml has no short")
    video, short = _is_file(video), _is_file(short)
    youtube = YouTube.sign_in()
    channel, uploads = youtube.channel(show)
    mark = f"{show.prefix}-{folder.name}"
    there, short_there = youtube.find(uploads, mark[:100], f"{mark[:94]}-short")
    text = _post(youtube, show, folder, script, facts, channel, short if want.short else video, short_there if want.short else there, want)
    if want.short or not (short or short_there):
        return text
    if short_there:
        state = short_there["status"]["privacyStatus"]
        return f"{text}\nIts Short is there too, {'public' if state == 'public' else 'still private'}: https://youtu.be/{short_there['id']}\n"
    try:
        return f"{text}\n{_post(youtube, show, folder, script, facts, channel, short, None, Asked(short=True))}"
    except YouTubeError as error:   # the episode is there: that must be told
        return f"{text}\n**Its Short was not uploaded.** {said(error)}. Reply `/publish short` to try again.\n"


def _post(youtube: YouTube, show: Show, folder: Path, script: dict, facts: dict, channel: str, video: Path | None, there: dict | None, want: Asked) -> str:
    """One video: the episode's, or its Short. `there` is the one that is on YouTube already."""
    reply, mark = "/publish short" if want.short else "/publish", f"{show.prefix}-{folder.name}"
    mark, name, found = f"{mark[:94]}-short" if want.short else mark[:100], title(show, script, want.title, want.short), sources(facts)
    public, notes = want.public, []
    if there and want.refilm:
        notes.append(f"The earlier copy is still there: [delete it](https://studio.youtube.com/video/{there['id']}/edit) when this one is right.")
    if there and not want.refilm:
        id, already = there["id"], there["status"]["privacyStatus"] == "public"
        if want.title or (public and not already):
            youtube.change(there, name if want.title else "", public and not already)
        name, public = name if want.title else there["snippet"]["title"], public or already
        notes.append("It was already on YouTube, so it wasn't uploaded again.")
    else:
        new = want.refilm or video is None
        if new:
            video = _film(show, folder, want.short)
            notes.append("It was filmed again just now, so watch all of it.")
        snippet = {"title": name, "description": description(script, facts, want.short, under=show.under), "tags": [mark, show.name, show.host, "stand-up comedy", "cartoon"], "categoryId": COMEDY,
                   "defaultLanguage": "en", "defaultAudioLanguage": "en"}
        id = youtube.upload(video, {"snippet": snippet, "status": {"privacyStatus": "public" if public else "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}})
        if want.short:   # YouTube takes a Short's picture from the Short itself
            notes.append("It has its title, description, “not made for kids” and the AI label.")
        else:
            try:
                youtube.cover(id, _picture(show, folder, script, new))
                notes.append("It has its title, description, cover, “not made for kids” and the AI label.")
            except Exception as error:   # the video is there: a missing cover must not hide that
                notes.append(f"It has no cover yet, so add one in YouTube Studio. {said(error) if isinstance(error, YouTubeError) else type(error).__name__}. YouTube takes covers only from a channel with a confirmed phone number.")
    if not found:
        notes.append("This episode's facts have no link to an article, so it names no source.")
    elif public:
        try:
            youtube.comment(id, channel, f"{_question(script)}\n\nSources:\n{found}")
            notes.append("The sources are in the description and in the first comment.")
        except YouTubeError as error:
            notes.append(f"The sources are in the description, but not in a comment. {said(error)}. Reply `{reply} public` to try again.")
    else:
        notes.append("The sources are in the description. They go in the first comment when it is public, because a private video takes none.")
    studio = f"https://studio.youtube.com/video/{id}/edit"
    if want.short:
        notes.append(f"To lead its viewers to the full show, once that is public: [open it in YouTube Studio]({studio}) and choose the episode under Related video.")
    state = "public" if public else "private: only you can see it"
    after = [] if public else ["", f"Watch it first. Then reply `{reply} public`, with another title after it if you like."]
    return "\n".join([f"### {'The Short' if want.short else 'On YouTube'}, {state}", "", f"**[{said(name)}](https://youtu.be/{id})** · [Open it in YouTube Studio]({studio})", "",
                      *(f"- {note}" for note in notes), *after]) + "\n"
