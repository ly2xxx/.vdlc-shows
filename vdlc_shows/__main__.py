"""The engine's commands, run from the root of the studio's repository.

    python -m vdlc_shows check --show shows/my-show   # what is there and what is missing
    python -m vdlc_shows find --show shows/my-show --out-dir out --done done.txt   # out/topics.md, the issue with the day's stories
    python -m vdlc_shows pick --show shows/my-show --body-file issue.md --pick 2 --out topic.json   # or --comment "/pick 2 focus on the price"
    python -m vdlc_shows write --show shows/my-show --pick topic.json --root shows/my-show/episodes --made made.json
    python -m vdlc_shows voice --show shows/my-show --episode shows/my-show/episodes/2026-12-22-a-story   # voice/ and timing.json
    python -m vdlc_shows film --show shows/my-show --episode shows/my-show/episodes/2026-12-22-a-story    # the video, once the voice is there
    python -m vdlc_shows short --show shows/my-show --episode shows/my-show/episodes/2026-12-22-a-story   # its best parts as an upright video, for a show with `short`
    python -m vdlc_shows book --show shows/my-show --episode shows/my-show/episodes/2026-12-22-a-story    # script.md, the PDF and cover.jpg
    python -m vdlc_shows trace --show shows/my-show --made made.json --notes run-notes   # run.json and how-it-was-made.md, from the notes of every machine
    python -m vdlc_shows report --show shows/my-show --made made.json --out-dir out   # what was made, for the pull request, the issue and the run's page
    python -m vdlc_shows mail --show shows/my-show --subject "..." --body-file report.md --attach book.pdf
    python -m vdlc_shows youtube --show shows/my-show --episode shows/my-show/episodes/2026-12-22-a-story --video a-story.mp4   # post it, private
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from . import settings, timing, trace
from .report import output, say   # what only one command needs is imported by that command


def _check(args: argparse.Namespace) -> int:
    from . import check
    report = check.run(args.show, args.episode)
    report.emit()
    return 1 if report.failed else 0


def _settings(args: argparse.Namespace) -> int:
    """NAME=value lines for the workflow: the show's name and prefix, its longest Short, and those of the repository's variables that are the show's."""
    show = settings.load(args.show)
    print(f"SHOW_NAME={' '.join(show.name.split())}\nSHOW_PREFIX={show.prefix}\nSHOW_SHORT={show.short}")
    variables = json.loads(os.environ.get("VARIABLES") or "{}")
    for setting in ("MODEL", "LANGUAGE", "YOUTUBE_CHANNEL", "VOICE", *(f"VOICE_{language}" for language in settings.LANGUAGES)):
        name = show.variable(setting)
        if value := " ".join(str(variables.get(name) or "").split()):
            print(f"{name}={value}")
    return 0


def _find(args: argparse.Namespace) -> int:
    from . import topics
    from .episode import said
    show = settings.load(args.show)
    earlier = args.done.read_text(encoding="utf-8") if args.done and args.done.exists() else ""
    done, languages = topics.made(show, earlier), topics.language(show, args.language or show.env("LANGUAGE"), show.languages)
    items = show.module("sources").items(done)
    listed = topics.suggest(show, items, done)
    before = [one["title"] for one in listed]
    stories = topics.repeats_last(show, listed, items, done, topics.recent(show, earlier, args.date))
    for n, one in enumerate(stories):
        if "repeats" in one and before[n] != one["title"]:
            say(f"- {said(one['title'])} moved after new stories: the same news as the last episode, {said(one['repeats'])}.")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "topics.md").write_text(topics.markdown(show, args.date, stories, languages), encoding="utf-8")
    output("stories", len(stories))
    trace.note(items=len(items), stories=[" · ".join(filter(None, (one["title"], one["why"]))) for one in stories])
    print(f"{len(stories)} stories from {len(items)} items -> {args.out_dir / 'topics.md'}")
    return 0


def _pick(args: argparse.Namespace) -> int:
    from . import episode, topics
    show = settings.load(args.show)
    if args.comment is not None:
        number, languages, note = topics.parse_pick(show, args.comment)
    else:
        number, languages, note = args.pick, topics.language(show, args.language, ()), " ".join(args.note.split())[:500]
    picked = topics.pick(show, args.body_file.read_text(encoding="utf-8"), number, languages, note)
    args.out.write_text(json.dumps(picked, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    names = " and ".join(settings.LANGUAGES[language] for language in picked["languages"])
    trace.note(number=number, story=topics.title(picked["topic"]), languages=picked["languages"], note=note, asked_by="a reply on the issue" if args.comment is not None else "the run")
    print(f"Making story {number}, **{episode.said(topics.title(picked['topic']))}**, in {names}" + (f", with the note “{episode.said(note)}”" if note else ""))
    return 0


def _write(args: argparse.Namespace) -> int:
    from . import write
    return write.run(settings.load(args.show), args.pick, args.root, args.made, args.issue)


def _voice(args: argparse.Namespace) -> int:
    from . import voice
    saved = json.loads(voice.record(settings.load(args.show), args.episode).read_text(encoding="utf-8"))
    say(f"The voice {saved['voice']}, {len(saved['lines'])} lines, {timing.clock(sum(line['speech'] for line in saved['lines']))} of speech")
    return 0


def _film(args: argparse.Namespace) -> int:
    from . import film
    video = film.make(settings.load(args.show), args.episode)
    script = json.loads((args.episode / "script.json").read_text(encoding="utf-8"))
    timing.apply_timing(args.episode, script)
    length = timing.LEAD + timing.length(script) + timing.WALK_OFF + timing.END_CARD
    say(f"**{video.name}**: " + ", ".join(filter(None, (timing.clock(length), f"{video.stat().st_size / 1e6:.1f} MB", film.loudness(video)))))
    return 0


def _short(args: argparse.Namespace) -> int:
    from . import episode, film, short
    video, best = film.make_short(settings.load(args.show), args.episode)
    say(f"**{video.name}**: " + ", ".join(filter(None, (timing.clock(short.length(best)), f"{video.stat().st_size / 1e6:.1f} MB", film.loudness(video)))))
    for segment in best["segments"]:
        say(f"- {episode.said(segment['hook'])}: {episode.said(segment['lines'][-1]['text'])}")
    return 0


def _book(args: argparse.Namespace) -> int:
    from . import book
    out, pages = book.make(settings.load(args.show), args.episode)
    say(f"**{out.name}**: {pages} pages")
    return 0


def _report(args: argparse.Namespace) -> int:
    from . import episode
    links = json.loads(args.links.read_text(encoding="utf-8")) if args.links else {}
    if not isinstance(links, dict):
        raise ValueError(f"{args.links} must be an object: a video's file name and its address")
    print(episode.report(settings.load(args.show), args.made, args.out_dir, links, tuple(args.skipped)))
    return 0


def _trace(args: argparse.Namespace) -> int:
    from . import episode, page
    made = json.loads(args.made.read_text(encoding="utf-8"))
    run, folder = trace.join(args.notes, settings.load(args.show).name, made["episode"]), Path(made["books"][0]["folder"])
    (folder / "run.json").write_text(run.model_dump_json(indent=2, exclude_unset=True) + "\n", encoding="utf-8")
    (folder / episode.PAGE).write_text(page.page(run, made["books"]), encoding="utf-8")
    print(f"{folder / 'run.json'} and {folder / episode.PAGE}: {len(run.spans)} steps")
    return 0


def _mail(args: argparse.Namespace) -> int:
    from . import mail
    mail.send(settings.load(args.show), args.subject, args.body_file, args.attach)
    return 0


def _youtube(args: argparse.Namespace) -> int:
    from . import youtube
    want = youtube.asked(args.comment) if args.comment is not None else youtube.Asked(args.short, args.public, args.refilm, args.title)
    text = youtube.publish(settings.load(args.show), args.episode, args.video, want, args.short_video)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    say(text)
    return 0


def _run(args: argparse.Namespace) -> int:
    try:
        return args.run(args)
    except (OSError, ValueError) as error:   # a file that is missing or damaged, or a show that isn't right
        print(f"error: {error}", file=sys.stderr)
        output("problem", error)
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vdlc_shows", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, run, text: str) -> argparse.ArgumentParser:
        out = commands.add_parser(name, help=text)
        out.add_argument("--show", type=Path, required=True, help="the show's folder")
        out.set_defaults(run=run)
        return out

    check = command("check", _check, "say what is there and what is missing in a show's folder")
    check.add_argument("--episode", type=Path, help="also check the script in this episode's folder")
    command("settings", _settings, "the show's name, prefix and variables, for the workflow")
    find = command("find", _find, "list the day's stories")
    find.add_argument("--out-dir", type=Path, required=True)
    find.add_argument("--done", type=Path, help="the text of earlier pull requests: the stories marked there are left out")
    find.add_argument("--language", default="", help="all, english or chinese")
    find.add_argument("--date", type=dt.date.fromisoformat, default=dt.datetime.now(dt.timezone.utc).date(), help="YYYY-MM-DD; today in UTC without it")
    pick = command("pick", _pick, "choose one story from the issue")
    pick.add_argument("--body-file", type=Path, required=True)
    which = pick.add_mutually_exclusive_group(required=True)
    which.add_argument("--pick", type=int)
    which.add_argument("--comment", help='the reply on the issue: "/pick 2 focus on the price"')
    pick.add_argument("--note", default="", help="with --pick: how to steer the jokes")
    pick.add_argument("--language", default="", help="with --pick: all, english or chinese")
    pick.add_argument("--out", type=Path, required=True)
    write = command("write", _write, "write the picked story's script in each of its languages")
    write.add_argument("--pick", type=Path, required=True)
    write.add_argument("--root", type=Path, required=True, help="the folder of the show's episodes")
    write.add_argument("--made", type=Path, required=True)
    write.add_argument("--issue", type=Path, help="the issue's text: when no script passes, go on to its next stories, up to the third")
    for name, run, text in (("voice", _voice, "record an episode's script"), ("film", _film, "film an episode whose voice is recorded"),
                            ("short", _short, "film the best parts of an episode as a Short, once its voice is recorded"),
                            ("book", _book, "make an episode's script book")):
        command(name, run, text).add_argument("--episode", type=Path, required=True, help="the episode's folder, with its script.json")
    joined = command("trace", _trace, "make one trace of the run's notes, and the page that shows it")
    joined.add_argument("--made", type=Path, required=True, help="what write --made wrote")
    joined.add_argument("--notes", type=Path, required=True, help="the folder with every job's notes")
    report = command("report", _report, "say what was made, for a person to read")
    report.add_argument("--made", type=Path, required=True, help="what write --made wrote")
    report.add_argument("--out-dir", type=Path, required=True)
    report.add_argument("--links", type=Path, help="a JSON object with the address of each video, by its file name")
    report.add_argument("--skipped", action="append", default=[], help="something the run left out, and why")
    post = command("mail", _mail, "send an email, when the MAIL_* settings are there")
    post.add_argument("--subject", required=True)
    post.add_argument("--body-file", type=Path, required=True)
    post.add_argument("--attach", type=Path, action="append", default=[])
    tube = command("youtube", _youtube, "post an episode's video on the show's YouTube channel, private unless you say so")
    tube.add_argument("--episode", type=Path, required=True, help="the episode's folder, with its script.json and facts.json")
    tube.add_argument("--video", type=Path, help="without it, the episode is filmed now, unless it is already there")
    tube.add_argument("--short-video", type=Path, help="the episode's Short: a new episode takes it along, private")
    tube.add_argument("--comment", help='the reply on the pull request: "/publish", then short, public, refilm and a title, all optional')
    tube.add_argument("--short", action="store_true", help="without --comment: only the Short")
    tube.add_argument("--refilm", action="store_true", help="without --comment: film it again and post that, even when an earlier one is there")
    tube.add_argument("--public", action="store_true", help="without --comment: for everyone to see")
    tube.add_argument("--title", default="", help="without --comment: another title than the script's")
    tube.add_argument("--out", type=Path, help="also write what was done to this file")
    args = parser.parse_args(argv)
    if args.command not in trace.STAGES:
        return _run(args)
    with trace.stage(args.command, getattr(args, "episode", None)):
        code = _run(args)
        trace.ended(code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
