"""Posting an episode, with a stand-in for YouTube that keeps the channel's videos and comments."""
from __future__ import annotations

import email.message
import io
import json
import re
import urllib.error
import urllib.parse

import pytest
from vdlc_shows import settings, youtube
from vdlc_shows.__main__ import main

SECRETS = {"YOUTUBE_CLIENT_ID": "client-1", "YOUTUBE_CLIENT_SECRET": "hush-secret", "YOUTUBE_TOKEN": "hush-refresh"}
SCRIPT = {"lang": "en", "title": "The Kettle", "logline": "A kettle <talks> back.", "end_card": ["Would you answer it?", "Comment: yes or no", "Test Night, with Pip"], "segments": []}
COMMENT = "Would you answer it? Comment: yes or no\n\nSources:\nKettle talks\nhttps://news.example/kettle"
FACTS = {"sources": [{"title": "Kettle talks", "url": "https://news.example/kettle"}, {"title": "Standings", "url": ""}], "sections": []}


class Answer(io.BytesIO):
    def __init__(self, body=None, **headers):
        super().__init__(json.dumps(body or {}).encode())
        self.headers = headers


def refuse(code, reason="", **headers):
    message = email.message.Message()
    for key, value in headers.items():
        message[key] = value
    body = {"error": {"message": "hush-secret in long words", "errors": [{"reason": reason}]}} if reason else {}
    return urllib.error.HTTPError("https://x", code, "no", message, io.BytesIO(json.dumps(body).encode()))


class Channel:
    """YouTube. `fail` holds errors to raise, by the request's name, each once."""

    def __init__(self, name="Test Night with Pip", id="UC1"):
        self.name, self.id, self.videos, self.comments, self.covers, self.asked, self.fail, self.sent = name, id, {}, [], {}, [], {}, b""

    def __call__(self, request):
        address = urllib.parse.urlsplit(request.full_url)
        query, body = dict(urllib.parse.parse_qsl(address.query)), request.data
        what = f"{request.get_method()} {address.path.rsplit('/v3/')[-1]}"
        self.asked.append(what)
        if self.fail.get(what):
            raise self.fail[what].pop(0)
        if what == "POST /token":
            assert dict(urllib.parse.parse_qsl(body.decode())) == {"client_id": "client-1", "client_secret": "hush-secret", "refresh_token": "hush-refresh", "grant_type": "refresh_token"}
            return Answer({"access_token": "hush-access"})
        assert request.get_header("Authorization") == "Bearer hush-access"
        if what == "GET channels":
            return Answer({"items": [{"id": self.id, "snippet": {"title": self.name}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        if what == "GET playlistItems":
            first = int(query.get("pageToken", 0))
            page = list(self.videos)[first:first + 50]
            return Answer({"items": [{"contentDetails": {"videoId": id}} for id in page]} | ({"nextPageToken": str(first + 50)} if len(self.videos) > first + 50 else {}))
        if what == "GET videos":
            return Answer({"items": [{"id": id} | self.videos[id] for id in query["id"].split(",")]})
        if what == "POST videos":
            assert query == {"uploadType": "resumable", "part": "snippet,status"}
            self.about = json.loads(body)
            return Answer(Location="https://up.example/session")
        if what == "PUT /session":
            span = request.get_header("Content-range")
            if span.startswith("bytes */"):
                raise refuse(308, **({"Range": f"bytes=0-{len(self.sent) - 1}"} if self.sent else {}))
            start, end, size = map(int, re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", span).groups())
            assert start == len(self.sent) and end == size - 1
            self.sent += body
            assert len(self.sent) == size
            id = f"vid{len(self.videos) + 1}"
            self.videos[id] = self.about
            return Answer({"id": id})
        if what == "POST thumbnails/set":
            self.covers[query["videoId"]] = body
            return Answer()
        if what == "PUT videos":
            new = json.loads(body)
            self.videos[new.pop("id")] |= new   # what the update leaves out of a part is gone
            assert query["part"] == ",".join(new)
            return Answer()
        if what == "GET commentThreads":
            return Answer({"items": [{"snippet": {"topLevelComment": {"snippet": {"authorChannelId": {"value": who}}}}} for who, _ in self.comments]})
        if what == "POST commentThreads":
            said = json.loads(body)["snippet"]
            assert self.videos[said["videoId"]]["status"]["privacyStatus"] == "public"
            self.comments.append((self.id, said["topLevelComment"]["snippet"]["textOriginal"]))
            return Answer()
        raise AssertionError(what)


@pytest.fixture
def tube(monkeypatch):
    channel = Channel()
    monkeypatch.setattr(youtube, "_open", channel)
    monkeypatch.setattr(youtube.time, "sleep", lambda seconds: None)
    for name, value in SECRETS.items():
        monkeypatch.setenv(name, value)
    return channel


@pytest.fixture
def episode(folder):
    out = folder / "episodes/2026-12-22-kettle"
    out.mkdir(parents=True)
    (out / "script.json").write_text(json.dumps(SCRIPT))
    (out / "facts.json").write_text(json.dumps(FACTS))
    (out / "cover.jpg").write_bytes(b"cover")
    (folder / "v.mp4").write_bytes(b"0123456789")
    return out


def post(folder, episode, *more):
    return main(["youtube", "--show", str(folder), "--episode", str(episode), "--video", str(folder / "v.mp4"), *more])


def test_it_is_private_until_someone_asks_and_never_there_twice(tube, folder, episode, capsys):
    assert post(folder, episode, "--comment", "/publish") == 0
    one = tube.videos["vid1"]
    assert tube.sent == b"0123456789" and tube.covers == {"vid1": b"cover"} and tube.comments == []
    assert one["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    assert one["snippet"]["title"] == "The Kettle | Test Night" and one["snippet"]["tags"][0] == "test-night-2026-12-22-kettle"
    assert one["snippet"]["description"] == ("A kettle ‹talks› back.\n\nWould you answer it? Comment: yes or no\n\nSources:\nKettle talks\nhttps://news.example/kettle\n\n" + youtube.MADE_WITH)
    text = capsys.readouterr().out
    assert "private: only you can see it" in text and "https://youtu.be/vid1" in text and "/publish public" in text

    assert post(folder, episode, "--comment", "/publish") == 0 and len(tube.videos) == 1 and tube.videos["vid1"]["status"]["privacyStatus"] == "private"
    before = one["snippet"]
    assert post(folder, episode, "--comment", "/publish public\r\nthanks") == 0
    assert len(tube.videos) == 1 and tube.videos["vid1"]["status"] == {"privacyStatus": "public", "selfDeclaredMadeForKids": False} and tube.videos["vid1"]["snippet"] == before
    assert tube.comments == [("UC1", COMMENT)]
    assert post(folder, episode, "--comment", "/publish public") == 0 and len(tube.comments) == 1
    assert post(folder, episode, "--comment", "/publish") == 0 and tube.videos["vid1"]["status"]["privacyStatus"] == "public"   # never taken back
    assert tube.asked.count("POST videos") == 1


def test_another_title_first_or_later(tube, folder, episode):
    assert post(folder, episode, "--comment", "/publish A kettle that talks") == 0 and tube.videos["vid1"]["snippet"]["title"] == "A kettle that talks | Test Night"
    before = dict(tube.videos["vid1"]["snippet"])
    assert post(folder, episode, "--comment", "/publish public Tea, <now>") == 0
    assert tube.videos["vid1"]["snippet"] == before | {"title": "Tea, ‹now› | Test Night"} and tube.videos["vid1"]["status"]["privacyStatus"] == "public"


def test_by_hand_it_can_be_public_at_once(tube, folder, episode):
    assert post(folder, episode, "--public", "--title", "Tea", "--out", str(folder / "done.md")) == 0
    assert tube.videos["vid1"]["status"]["privacyStatus"] == "public" and len(tube.comments) == 1 and "### On YouTube, public" in (folder / "done.md").read_text()


@pytest.mark.parametrize("comment", ["", "publish", "/published", "/publishpublic"])
def test_other_words_post_nothing(tube, folder, episode, comment, capsys):
    assert post(folder, episode, "--comment", comment) == 2 and tube.asked == [] and "/publish public" in capsys.readouterr().err


def test_another_channels_key_posts_nothing_and_does_not_name_it(tube, folder, episode, monkeypatch, capsys):
    tube.name = "Somebody Private"
    assert post(folder, episode) == 2 and tube.videos == {}
    out = capsys.readouterr()
    assert "another channel than Test Night's" in out.err and "TEST_NIGHT_YOUTUBE_CHANNEL" in out.err and "Somebody" not in out.err + out.out
    monkeypatch.setenv("TEST_NIGHT_YOUTUBE_CHANNEL", "UC1")
    assert post(folder, episode) == 0 and len(tube.videos) == 1
    tube.name = "Test Night"
    monkeypatch.setenv("TEST_NIGHT_YOUTUBE_CHANNEL", "UC2")
    assert post(folder, episode) == 2


@pytest.mark.parametrize("name", list(SECRETS))
def test_a_missing_secret_is_named(tube, folder, episode, monkeypatch, name, capsys):
    monkeypatch.setenv(name, " ")
    assert post(folder, episode) == 2 and tube.asked == [] and f"{name} not set" in capsys.readouterr().err


def test_a_key_that_ended_says_what_to_do_and_no_secret(tube, folder, episode, capsys):
    error = refuse(400)
    error.fp = error.file = io.BytesIO(b'{"error": "invalid_grant", "error_description": "hush-refresh"}')
    error.read = error.fp.read
    tube.fail["POST /token"] = [error]
    assert post(folder, episode) == 2
    out = capsys.readouterr()
    assert "make a new refresh token" in out.err and "hush" not in out.err + out.out


def test_a_refusal_gives_its_reason_and_not_its_words(tube, folder, episode, capsys):
    tube.fail["POST videos"] = [refuse(403, "somethingNew")]
    assert post(folder, episode) == 2
    out = capsys.readouterr()
    assert "YouTube didn't take the video: somethingNew" in out.err and "hush" not in out.err + out.out


def test_a_broken_upload_goes_on_where_it_stopped(tube, folder, episode):
    def half(*_):
        tube.sent = b"01234"
        return ConnectionResetError()
    real = tube.__call__

    def opened(request):
        if request.data == b"0123456789" and not tube.sent:
            raise half()
        return real(request)
    youtube._open, before = opened, youtube._open
    try:
        assert post(folder, episode) == 0
    finally:
        youtube._open = before
    assert tube.sent == b"0123456789" and len(tube.videos) == 1


def test_an_upload_that_never_arrives_is_an_error(tube, folder, episode, capsys):
    tube.fail["PUT /session"] = [refuse(503) for _ in range(9)]
    assert post(folder, episode) == 2 and tube.videos == {} and "didn't take the video: HTTP 503" in capsys.readouterr().err


def test_a_refused_cover_or_comment_is_told_and_the_video_stays(tube, folder, episode, capsys):
    tube.fail["POST thumbnails/set"] = [refuse(403, "forbidden")]
    tube.fail["POST commentThreads"] = [refuse(403, "commentsDisabled") for _ in range(9)]
    assert post(folder, episode, "--public") == 0 and len(tube.videos) == 1 and tube.comments == []
    text = capsys.readouterr().out
    assert "It has no cover yet" in text and "but not in a comment" in text


def test_a_comment_waits_for_a_video_that_is_only_just_public(tube, folder, episode):
    tube.fail["GET commentThreads"] = [refuse(404, "videoNotFound")]
    assert post(folder, episode, "--public") == 0 and len(tube.comments) == 1


def test_a_channel_without_videos_has_no_list(tube, folder, episode):
    tube.fail["GET playlistItems"] = [refuse(404, "playlistNotFound")]
    assert post(folder, episode) == 0 and len(tube.videos) == 1


def test_a_failed_upload_is_not_the_episode(tube, folder, episode):
    tube.videos["old"] = {"snippet": {"title": "x", "tags": ["test-night-2026-12-22-kettle"]}, "status": {"uploadStatus": "failed", "privacyStatus": "private"}}
    assert post(folder, episode) == 0 and "vid2" in tube.videos


def test_an_episode_without_a_cover_gets_its_first_scene(tube, folder, episode, monkeypatch):
    (episode / "cover.jpg").unlink()
    monkeypatch.setattr(youtube, "_picture", lambda show, where, script, new: b"scene" if where == episode and not new else b"")
    assert post(folder, episode) == 0 and tube.covers == {"vid1": b"scene"}


def test_the_new_picture_is_the_stages_own_cover_or_its_first_scene(folder, episode, monkeypatch):
    from PIL import Image
    show = settings.load(folder)
    script, stage = {"segments": []}, type("Show", (), {"__init__": lambda self, script: None, "stills": lambda self: [Image.new("RGB", (64, 36), "red")]})
    monkeypatch.setattr(show.module("stage"), "Show", stage)
    first = youtube._picture(show, episode, script, new=True)
    stage.cover = lambda self: Image.new("RGB", (64, 36), "blue")
    assert first != youtube._picture(show, episode, script, new=True) and youtube._picture(show, episode, script, new=False) == b"cover"


def test_only_english_and_only_a_real_video(tube, folder, episode, capsys):
    (folder / "v.mp4").write_bytes(b"")
    assert post(folder, episode) == 2 and "there is no video" in capsys.readouterr().err
    (episode / "script.json").write_text(json.dumps(SCRIPT | {"lang": "zh"}))
    assert post(folder, episode) == 2 and "only English" in capsys.readouterr().err and tube.asked == []


def test_the_words_fit_and_only_addresses_are_sources(folder):
    show = settings.load(folder)
    long = youtube.title(show, SCRIPT, "word " * 60)
    assert len(long) <= 100 and long.endswith("… | Test Night")
    many = {"sources": [{"title": f"Story {n}", "url": f"https://news.example/{n}/" + "x" * 90} for n in range(80)]}
    text = youtube.description(SCRIPT, many)
    assert len(text) <= 5000 and text.endswith(youtube.MADE_WITH) and "Story 0\n" in text and re.search(r"Story \d+\nhttps://\S+\n\n" + re.escape(youtube.MADE_WITH), text)
    assert youtube.sources({"sources": [{"title": "a", "url": "javascript:x"}, {"title": "", "url": "https://a.example"}]}) == "https://a.example" and youtube.sources({}) == ""
    assert "Sources" not in youtube.description(SCRIPT, {})
    tagged = SCRIPT | {"hashtags": ["Kettle", "HotWater", "Comedy"]}
    assert youtube.description(tagged, FACTS) == youtube.description(SCRIPT, FACTS) + "\n\n#Kettle #HotWater #Comedy"
    text = youtube.description(tagged, many)
    assert len(text) <= 5000 and text.endswith(youtube.MADE_WITH + "\n\n#Kettle #HotWater #Comedy")   # sources make room for them
    assert youtube.description(SCRIPT | {"hashtags": ["not one", "2026", 7, "<b>"]}, FACTS) == youtube.description(SCRIPT, FACTS)   # by a person's hand


def test_filmed_again_it_is_a_new_video_and_the_old_one_is_named(tube, folder, episode, monkeypatch, capsys):
    made = []
    monkeypatch.setattr(youtube, "_film", lambda show, where, short: made.append(where) or folder / "v.mp4")
    monkeypatch.setattr(youtube, "_picture", lambda show, where, script, new: b"new scene" if new else b"old")
    assert post(folder, episode) == 0 and made == [] and tube.covers == {"vid1": b"old"}
    tube.sent = b""
    assert post(folder, episode, "--comment", "/publish refilm A new one") == 0
    assert made == [episode] and tube.covers["vid2"] == b"new scene" and tube.videos["vid2"]["snippet"]["title"] == "A new one | Test Night" and tube.videos["vid2"]["status"]["privacyStatus"] == "private"
    text = capsys.readouterr().out
    assert "video/vid1/edit" in text and "filmed again just now" in text


def test_without_a_video_it_is_filmed_only_when_it_is_not_there(tube, folder, episode, monkeypatch):
    made = []
    monkeypatch.setattr(youtube, "_film", lambda show, where, short: made.append(where) or folder / "v.mp4")
    monkeypatch.setattr(youtube, "_picture", lambda *_: b"scene")
    words = ["youtube", "--show", str(folder), "--episode", str(episode)]
    assert main(words) == 0 and made == [episode]
    assert main([*words, "--public"]) == 0 and made == [episode] and len(tube.videos) == 1 and len(tube.comments) == 1


@pytest.mark.parametrize("comment, wishes, title", [
    ("/publish", "", ""), ("/publish public", "public", ""), ("/publish refilm", "refilm", ""), ("/publish public refilm Tea time", "public refilm", "Tea time"), ("/publish Refilm public", "public refilm", ""),
    ("/publish A public tea", "", "A public tea"), ("/publish public public tea", "public", "public tea"), ("/publish short", "short", ""), ("/publish short public", "short public", ""),
    ("/publish public Short Tea", "short public", "Tea"), ("/publish refilm short public", "short public refilm", ""), ("/publish A short tea", "", "A short tea")])
def test_what_a_reply_asks_for(comment, wishes, title):
    assert youtube.asked(comment) == youtube.Asked(**dict.fromkeys(wishes.split(), True), title=title)


BARE = ["/publish", "/publish public", "/publish short", "/publish refilm"]


@pytest.mark.parametrize("bare", BARE)
@pytest.mark.parametrize("mark", list(".,;:!?"))
def test_one_sentence_mark_after_a_command_word_is_ignored(mark, bare):
    assert youtube.asked(bare + mark) == youtube.asked(bare)


@pytest.mark.parametrize("bare", BARE)
@pytest.mark.parametrize("marks", ["..", ",,", ".;", ":!", "??", ".:!?"])
def test_several_sentence_marks_after_a_command_word_are_ignored(marks, bare):
    assert youtube.asked(bare + marks) == youtube.asked(bare)


def test_a_full_stop_after_short_public_is_not_a_title():
    assert youtube.asked("/publish short public.") == youtube.asked("/publish short public") == youtube.Asked(short=True, public=True)
    assert youtube.asked("/publish. Short, public!") == youtube.Asked(short=True, public=True)


def test_a_title_after_public_command_is_unchanged():
    assert youtube.asked("/publish public. A title") == youtube.asked("/publish public A title")


@pytest.mark.parametrize("title", ["A title.", "A public. tea", "Shorts.", "Short.ly", "refilmed."])
def test_punctuation_after_a_custom_title_is_kept(title):
    assert youtube.asked(f"/publish public {title}") == youtube.Asked(public=True, title=title)


@pytest.mark.parametrize("comment", ["", "not a publish reply", ".", "/publish.public"])
def test_an_empty_comment_asks_for_nothing(comment):
    with pytest.raises(ValueError, match='must begin with "/publish"'):
        youtube.asked(comment)


@pytest.fixture
def with_short(folder, episode):
    """The show makes Shorts, and the episode's run made one."""
    toml = folder / "show.toml"
    toml.write_text("short = 45\n" + toml.read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "s.mp4").write_bytes(b"short")
    return "--short-video", str(folder / "s.mp4")


def seen(tube):
    """{the first tag: whether everyone can see it}"""
    return {video["snippet"]["tags"][0].removeprefix("test-night-2026-12-22-"): video["status"]["privacyStatus"] == "public" for video in tube.videos.values()}


@pytest.fixture
def uploads(tube, monkeypatch):
    """The files that were uploaded, in order."""
    files, real = [], youtube.YouTube.upload

    def upload(self, video, about):
        files.append(video.name)
        tube.sent = b""
        return real(self, video, about)
    monkeypatch.setattr(youtube.YouTube, "upload", upload)
    return files


def test_a_new_episode_takes_its_short_along_and_only_its_own_word_makes_it_public(tube, folder, episode, with_short, uploads, capsys):
    assert post(folder, episode, *with_short, "--comment", "/publish") == 0
    assert uploads == ["v.mp4", "s.mp4"] and seen(tube) == {"kettle": False, "kettle-short": False} and tube.covers == {"vid1": b"cover"}
    about = tube.videos["vid2"]["snippet"]
    assert about["title"] == "The Kettle | Test Night #Shorts" and "\n\nThe full show is on this channel: The Kettle\n\n" in about["description"] and "https://news.example/kettle" in about["description"]
    text = capsys.readouterr().out
    assert text.index("### On YouTube, private") < text.index("### The Short, private") and "reply `/publish short public`" in text and "under Related video" in text

    assert post(folder, episode, *with_short, "--comment", "/publish public") == 0 and seen(tube) == {"kettle": True, "kettle-short": False} and len(tube.comments) == 1
    assert "Its Short is there too, still private: https://youtu.be/vid2" in capsys.readouterr().out
    assert post(folder, episode, "--short-video", with_short[1], "--comment", "/publish short public Tea") == 0
    assert uploads == ["v.mp4", "s.mp4"] and seen(tube) == {"kettle": True, "kettle-short": True} and tube.videos["vid2"]["snippet"]["title"] == "Tea | Test Night #Shorts" and tube.videos["vid1"]["snippet"]["title"] == "The Kettle | Test Night"


def test_public_at_once_is_not_for_the_short(tube, folder, episode, with_short, uploads):
    assert post(folder, episode, *with_short, "--public", "--title", "Tea") == 0
    assert seen(tube) == {"kettle": True, "kettle-short": False} and tube.videos["vid2"]["snippet"]["title"].startswith("The Kettle |")


def test_only_the_short(tube, folder, episode, with_short, uploads):
    assert main(["youtube", "--show", str(folder), "--episode", str(episode), *with_short, "--short"]) == 0
    assert uploads == ["s.mp4"] and seen(tube) == {"kettle-short": False} and tube.covers == {}


def test_a_short_that_youtube_refuses_does_not_hide_the_episode(tube, folder, episode, with_short, uploads, capsys):
    real = tube.__call__

    def opened(request):
        if uploads[-1:] == ["s.mp4"] and request.data == b"short":
            raise refuse(403, "quotaExceeded")
        return real(request)
    youtube._open, before = opened, youtube._open
    try:
        assert post(folder, episode, *with_short) == 0
    finally:
        youtube._open = before
    out = capsys.readouterr().out
    assert seen(tube) == {"kettle": False} and "### On YouTube, private" in out and "**Its Short was not uploaded.**" in out and "Reply `/publish short`" in out and "hush" not in out


def test_a_short_can_be_filmed_again(tube, folder, episode, with_short, uploads, monkeypatch, capsys):
    made = []
    monkeypatch.setattr(youtube, "_film", lambda show, where, short: made.append(short) or folder / "s.mp4")
    for _ in range(2):
        assert main(["youtube", "--show", str(folder), "--episode", str(episode), "--comment", "/publish short refilm"]) == 0
    assert made == [True, True] and seen(tube) == {"kettle-short": False} and len(tube.videos) == 2 and "video/vid1/edit" in capsys.readouterr().out


def test_a_show_without_shorts_says_so(tube, folder, episode, capsys):
    assert post(folder, episode, "--comment", "/publish short") == 2 and tube.asked == [] and "Test Night makes no Shorts" in capsys.readouterr().err


def test_a_short_file_that_is_not_there_is_an_error(tube, folder, episode, with_short, capsys):
    (folder / "s.mp4").write_bytes(b"")
    assert post(folder, episode, *with_short) == 2 and tube.asked == [] and "there is no video s.mp4" in capsys.readouterr().err


def test_an_episode_among_older_uploads_is_found(tube, folder, episode):
    """Two uploads a day, and a file is kept for 30 days: one page of 50 is not enough."""
    for n in range(70):
        tube.videos[f"old{n}"] = {"snippet": {"title": "x", "tags": [f"other-{n}"]}, "status": {"uploadStatus": "processed", "privacyStatus": "public"}}
    tube.videos["old60"]["snippet"]["tags"] = ["test-night-2026-12-22-kettle"]
    assert post(folder, episode) == 0 and "POST videos" not in tube.asked and tube.asked.count("GET playlistItems") == 2


UNDER = ("Subscribe", "Watch the other show")
LINES = "Subscribe\nWatch the other show\n\nSources:\nKettle talks\nhttps://news.example/kettle\n\n"


@pytest.fixture
def with_under(folder):
    toml = folder / "show.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace("[voices]", 'under = ["Subscribe", "Watch the other show"]\n\n[voices]', 1), encoding="utf-8")


def test_under_lines_come_immediately_before_the_sources():
    text = youtube.description(SCRIPT, FACTS, under=UNDER)
    assert "Comment: yes or no\n\n" + LINES + youtube.MADE_WITH in text and LINES in youtube.description(SCRIPT, FACTS, short=True, under=UNDER)
    assert "Comment: yes or no\n\nSubscribe\nWatch the other show\n\n" + youtube.MADE_WITH in youtube.description(SCRIPT, {}, under=UNDER)   # also without a source
    assert "\n\n‹b› tea\n\nSources:" in youtube.description(SCRIPT, FACTS, under=("<b>  tea",))   # YouTube refuses < and >


def test_without_under_no_lines_are_added():
    text = youtube.description(SCRIPT, FACTS)
    assert text == youtube.description(SCRIPT, FACTS, under=()) and "Subscribe" not in text


def test_the_sources_make_room_for_the_under_lines():
    many = {"sources": [{"title": f"Story {n}", "url": f"https://news.example/{n}/" + "x" * 90} for n in range(80)]}
    text = youtube.description(SCRIPT, many, under=UNDER)
    assert len(text) <= youtube.DESCRIPTION and "Subscribe\nWatch the other show\n\nSources:\nStory 0\n" in text and text.endswith(youtube.MADE_WITH)
    assert "x" * 6000 in youtube.description(SCRIPT, FACTS, under=("x" * 6000,))   # it ends: YouTube says what is wrong


def test_a_new_upload_gets_the_under_lines_before_the_sources(tube, folder, episode, with_under):
    assert post(folder, episode, "--comment", "/publish") == 0 and LINES in tube.videos["vid1"]["snippet"]["description"]


def test_a_new_short_description_gets_the_under_lines(tube, folder, episode, with_under, with_short, uploads):
    assert post(folder, episode, *with_short, "--comment", "/publish") == 0 and uploads == ["v.mp4", "s.mp4"]
    about = tube.videos["vid2"]["snippet"]
    assert about["title"].endswith("#Shorts") and LINES in about["description"]


def test_the_first_comment_starts_with_the_question(tube, folder, episode):
    assert post(folder, episode, "--comment", "/publish public") == 0 and tube.comments == [("UC1", COMMENT)]
    assert COMMENT.startswith(" ".join(SCRIPT["end_card"][:2]) + "\n\nSources:\n")


def test_the_first_comment_has_no_under_lines(tube, folder, episode, with_under):
    assert post(folder, episode, "--comment", "/publish public") == 0 and tube.comments == [("UC1", COMMENT)]
