"""Whole runs of the workflow, from start to end: its real scripts, conditions and hand-overs, with stand-ins for GitHub, the model, the voice and ffmpeg."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from actions import Run
from conftest import FIXTURE
from vdlc_shows.record import Run as Trace

TESTS = Path(__file__).resolve().parent
ENGINE, EPISODES = TESTS.parent, "shows/my/episodes"
LIFT, CHAIR = "the-lift-wants-a-word", "a-chair-goes-on-holiday"   # the first and the second story of the stand-in's list
MAIL = {"MAIL_USERNAME": "show@example.com", "MAIL_PASSWORD": "hunter2", "MAIL_TO": "me@example.com"}
SCHEDULE = {"event_name": "schedule", "event": {}}
# what fails, what started it, its inputs, its secrets
RUNS = {"daily": ("", SCHEDULE, {}, MAIL),
        "repeat": ("repeat", SCHEDULE, {}, {}),
        "trouble": ("write-Lift voice-en film-zh ping", SCHEDULE, {}, {}),
        "no short": ("film-short", SCHEDULE, {}, {}),
        "slow short": ("slow-short", SCHEDULE, {}, {}),
        "no script": ("write", SCHEDULE, {}, {}),
        "one language": ("write-zh book-en pull", SCHEDULE, {}, {}),
        "quiet": ("news", SCHEDULE, {}, {}),
        "slow": ("slow-film", SCHEDULE, {}, {}),
        "no page": ("slow-trace", SCHEDULE, {}, {}),
        "pick": ("", {"event_name": "issue_comment", "event": {"issue": {"number": 7}, "comment": {"id": 3, "body": "/pick 2 english $(touch hacked) `touch hacked`"}}}, {}, {}),
        "by hand": ("write", {"event_name": "workflow_dispatch", "event": {}}, {"issue": "7", "pick": "1", "note": "--louder", "language": "chinese"}, {}),
        "wrong pick": ("", {"event_name": "workflow_dispatch", "event": {}}, {"issue": "7", "pick": "9"}, {}),
        "no issue": ("", {"event_name": "workflow_dispatch", "event": {}}, {"issue": "7; touch hacked"}, {})}


def git(*args: str, at: Path) -> str:
    return subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *args], cwd=at, check=True, capture_output=True, text=True, encoding="utf-8").stdout


class Rehearsal:
    """One run of a studio with the invented show in shows/my, and what it told GitHub."""

    def __init__(self, folder: Path, fails: str, started: dict, inputs: dict, secrets: dict):
        self.folder, self.calls, tools = folder, folder / "calls", folder / "tools"
        for each in (self.calls, tools, folder / "source" / EPISODES):
            each.mkdir(parents=True)
        shutil.copytree(FIXTURE, folder / "source/shows/my", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        with (folder / "source/shows/my/show.toml").open("r+", encoding="utf-8") as file:   # this one makes Shorts
            settings = file.read().replace("seconds = [120, 185]\n", "seconds = [120, 185]\nshort = 45\n")
            file.seek(0)
            file.write(settings)
        for args in (("init", "-qb", "main"), ("add", "."), ("commit", "-qm", "the studio"), ("clone", "-q", "--bare", ".", str(folder / "studio.git"))):
            git(*args, at=folder / "source")
        for name, script in {"python": f'shift 2\nexec "{sys.executable}" "{TESTS}/stand_in.py" "$@"', "gh": f'exec "{sys.executable}" "{TESTS}/stand_in_gh.py" "$@"', "sudo": "exit 0", "pip": "exit 0",
                             "curl": 'printf "%s\\n" "$*" >> "$STAND_IN_CALLS/curl.txt"\ncase " $STAND_IN_FAILS " in *" ping "*) exit 22;; esac'}.items():
            (tools / name).write_text(f"#!/bin/bash\n{script}\n", encoding="utf-8")
            (tools / name).chmod(0o755)
        topics = [{"title": title, "sources": [{"key": f"test:{n}", "source": "Test Wire", "title": title}]} for n, title in ((3, "The Lift Wants a Word"), (2, "A Chair Goes on Holiday"))]
        (self.calls / "issue.md").write_text(f'<!-- test-night-topics 2026-12-22 {json.dumps({"languages": ["en", "zh"], "topics": topics})} -->\n', encoding="utf-8")
        github = {"repository": "owner/studio", "repository_owner": "owner", "server_url": "https://github.com", "run_id": 99, "run_number": 4, "run_attempt": 1, "token": "a token", "workflow": "My Show"}
        self.run = Run(ENGINE / ".github/workflows/vdlc-github-show.yml", folder / "run", folder / "studio.git", ENGINE, tools, github | started, {"show": "shows/my"} | inputs,
                       {"OLLAMA_API_KEY": "a key"} | secrets, {"TEST_NIGHT_MODEL": "a-model", "OTHER": "not for this show"}, {"STAND_IN_CALLS": str(self.calls), "STAND_IN_FAILS": fails}).start()
        self.results, self.pages = self.run.results, self.run.pages

    def told(self, name: str) -> str:
        file = self.calls / name
        return file.read_text(encoding="utf-8") if file.exists() else ""

    def comments(self) -> list[str]:
        return self.told("comments.md").split("\n=====\n")[:-1]

    def file(self, name: str) -> str:
        """A file of the episode's first folder, as its pull request has it."""
        branch = next(name for name in self.branches() if name != "main")
        return git("show", f"{branch}:{EPISODES}/{branch.split('/')[1].rsplit('-', 1)[0]}/{name}", at=self.folder / "studio.git")

    def branches(self) -> list[str]:
        return git("branch", "--format=%(refname:short)", at=self.folder / "studio.git").split()


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """Every run, four at a time: each is mostly waiting for its own commands."""
    with ThreadPoolExecutor(4) as side_by_side:
        started = {name: side_by_side.submit(Rehearsal, tmp_path_factory.mktemp(name.replace(" ", "-")), *what) for name, what in RUNS.items()}
    return {name: one.result() for name, one in started.items()}


def results(rehearsal, failed="", skipped=""):
    return rehearsal.results == {id: "failure" if id in failed.split() else "skipped" if id in skipped.split() else "success" for id in ("find", "write", "voice", "film", "book", "publish", "report")}


def test_a_daily_run_makes_the_first_story(runs):
    run = runs["daily"]
    assert results(run, skipped="report")
    branch = next(name for name in run.branches() if name != "main")
    day = branch[11:21]
    assert branch == f"test-night/{day}-{LIFT}-4.1"
    files = git("diff", "--name-only", "main", branch, at=run.folder / "studio.git").split()
    kept = ("check.json", "cover.jpg", "facts.json", "script.json", "script.md", "timing.json")
    assert files == sorted([f"{EPISODES}/{day}-{LIFT}{end}/{name}" for end in ("", "-zh") for name in (*kept, f"test-night-{day}-{LIFT}{end}.pdf")]
                           + [f"{EPISODES}/{day}-{LIFT}/{name}" for name in ("how-it-was-made.md", "run.json")])   # no video, no recording
    assert git("log", "-1", "--format=%an|%s|%b", branch, at=run.folder / "studio.git").strip() == \
        "github-actions[bot]|Test Night episode: The $(touch hacked) `lift` / 你的腿|From #7. Run: https://github.com/owner/studio/actions/runs/99"
    name = f"test-night-{day}-{LIFT}"
    assert {each.name for each in run.run.artifacts.iterdir()} == {f"{name}-{kind}-{language}" for kind in ("video", "book") for language in ("en", "zh")} | {f"{name}-short-en"} \
        | {"work-script", "work-trace-find", "work-trace-write"} | {f"work-{what}{stage}-{language}" for what in ("", "trace-") for stage in ("voice", "film", "book") for language in ("en", "zh")}


def test_a_run_after_the_same_news_makes_the_next_story(runs):
    run = runs["repeat"]
    assert results(run, skipped="report") and any(name.endswith("-a-chair-goes-on-holiday-4.1") for name in run.branches())
    page, note = run.pages["1 · Find the stories"], "*The same news as the last episode, Going \\*Up\\*, so it is not made today. Reply /pick 2 to make it anyway.*"
    assert "- The Lift Wants a Word moved after new stories: the same news as the last episode, Going \\*Up\\*.\n" in page
    assert page.index("### 1. A Chair") < page.index("### 2. The Lift") < page.index(note) and "Making story 1, **A Chair Goes on Holiday**" in run.comments()[0]
    for text in (run.told("pull.md"), run.comments()[-1]):   # and tomorrow's run can read what this one told
        assert "<!-- test-night-about " in text and '"news":["A Chair Goes on Holiday"]' in text


def test_the_stories_already_made_here_are_left_out(runs):
    """The stand-in's pull requests: this show's own, one from a stranger's copy, and another show's."""
    page = runs["daily"].pages["1 · Find the stories"]
    assert page.startswith("The topics issue: https://github.com/owner/studio/issues/7\n\n") and "### 1. The Lift" in page and "### 2. A Chair" in page and "Kettle" not in page
    calls = runs["daily"].told("calls.txt")
    assert "issue comment 5 --repo owner/studio --body Superseded by #7." in calls and "issues/5 -f state=closed -f state_reason=not_planned" in calls and "issue comment 7" not in calls
    assert "labels[]=test-night-topics -f assignees[]=owner" in calls and calls.index("label create test-night-topics --repo owner/studio ") < calls.index("labels[]=")


def test_each_stage_says_what_it_made(runs):
    pages = runs["daily"].pages
    each = {f"{stage} ({language})" for stage in ("3 · Record the voice", "4 · Film the video", "5 · Make the script book") for language in ("English", "Chinese")}
    assert set(pages) == each | {"1 · Find the stories", "2 · Write the script", "6 · Open the pull request"}
    assert "## Story 1: The Lift Wants a Word\n### English\n- Try 1: passed\n" in pages["2 · Write the script"] and "### Chinese\n" in pages["2 · Write the script"]
    assert pages["3 · Record the voice (Chinese)"].startswith("The voice pip-zh, 18 lines, 0:")
    assert "-15.0 LUFS" in pages["4 · Film the video (English)"] and "[Download the video](https://example.test/test-night-" in pages["4 · Film the video (English)"]
    assert "-zh.pdf**: 10 pages" in pages["5 · Make the script book (Chinese)"] and "[Download the book](https://example.test/" in pages["5 · Make the script book (Chinese)"]


def test_the_last_job_the_issue_and_the_pull_request_show_the_same_table(runs):
    run = runs["daily"]
    page, pull, (started, ready) = run.pages["6 · Open the pull request"], run.told("pull.md"), run.comments()
    rows = [line for line in page.splitlines() if line.startswith("|")]
    assert rows[0] == "|  | English | Chinese |" and rows[2].count("[Download](https://example.test/test-night-") == 2 and rows[4].count("[PDF](https://github.com/owner/studio/blob/test-night/") == 2
    assert re.fullmatch(r"\| \*\*Short\*\* \| \[Download\]\(https://example.test/test-night-[\w-]+-short-en\), 0:\d\d, 0.0 MB: A short hook \+ A short hook \+ A short hook \| – \|", rows[3])
    assert all(line in pull and line in ready for line in rows)
    assert started.startswith("Making story 1, **The Lift Wants a Word**, in English and Chinese\n") and "actions/runs/99" in started
    assert "review [the pull request](https://github.com/owner/studio/pull/8)" in page and "Skipped" not in page and pull.startswith("Test Night: The $(touch hacked) `lift` / 你的腿\n")
    assert "<!-- test-night-story " in pull and "<!-- test-night-story " in ready


def test_the_emails_have_the_books_first(runs):
    stories, ready = (json.loads(line) for line in runs["daily"].told("mail.txt").splitlines())
    assert stories[0].startswith("Test Night topics ") and stories[1].startswith("The topics issue, to follow the episode or pick another story: https://github.com/owner/studio/issues/7\n") and stories[2] == []
    assert ready[0] == "Test Night episode: The $(touch hacked) `lift` / 你的腿" and [name.rsplit(".")[-1] for name in ready[2]] == ["pdf", "pdf", "mp4", "mp4", "mp4"] and sum(name.endswith("-short.mp4") for name in ready[2]) == 1


def test_without_mail_secrets_it_says_so(runs):
    said = "the email, because the MAIL_* secrets are not set."
    pages = runs["trouble"].pages
    assert said in pages["1 · Find the stories"] and f"**Skipped:** {said}" in pages["6 · Open the pull request"] and runs["trouble"].told("mail.txt") == ""


def test_what_fails_never_stops_the_rest(runs):
    """No script for the first story, no English voice, no Chinese video."""
    run = runs["trouble"]
    assert results(run, failed="voice film") and [name for name in run.branches() if CHAIR in name]
    page = run.pages["2 · Write the script"]
    assert page.index("## Story 1: The Lift") < page.index("- Try 3: 4 problem(s)\n  - ") < page.index("## Story 2: A Chair")
    assert "::warning title=Test Night::no script for this story; trying story 2" in run.run.logs["2 · Write the script"]
    _, ready, failure = run.comments()
    assert ready.count("not made, see [the run]") == 3 and ready.count("[PDF](") == 2   # two videos and the Short
    assert failure.startswith("### My Show: a stage failed\n\n- **3 · Record the voice (English)**\n\n      the voice model could not be downloaded\n")
    assert "- **4 · Film the video (English)**\n\n      " in failure and "record the voice first\n" in failure and "- **4 · Film the video (Chinese)**\n\n      ffmpeg ended with 1: no space left\n" in failure
    assert "Everything else was made and is in the pull request." in failure and "Reply `/pick <number>`" in failure and run.pages["Report what went wrong"].strip() == failure.strip()


def test_the_short_is_made_of_the_chosen_parts(runs):
    run = runs["daily"]
    assert "- Clips for the Short, ranked by the model: part 1 (A short hook), part 3 (A short hook)\n" in run.pages["2 · Write the script"]
    page = run.pages["4 · Film the video (English)"]
    assert page.index("[Download the video]") < page.index("-short.mp4**: 0:") < page.index("[Download the Short](https://example.test/test-night-") and "Short" not in run.pages["4 · Film the video (Chinese)"]
    branch = next(name for name in run.branches() if name != "main")
    script = json.loads(git("show", f"{branch}:{EPISODES}/{branch[11:21]}-{LIFT}/script.json", at=run.folder / "studio.git"))
    assert script["short"] == [{"part": 1, "from": 1, "to": 1}, {"part": 3, "from": 1, "to": 4}]


@pytest.mark.parametrize("name, why", [("no short", "ffmpeg ended with 1: no space left"), ("slow short", "It gave no reason, or ran out of time")])
def test_a_short_that_fails_costs_nothing_else(runs, name, why):
    run = runs[name]
    page, (_, ready) = run.pages["4 · Film the video (English)"], run.comments()
    assert results(run, skipped="report") and "**The Short was not made.** Everything else goes on.\n\n    " in page and why in page and "[Download the video]" in page
    assert "| **Short** | not made, see [the run]" in ready and ready.count("[Download](") == 2 and not any("-short-en" in each.name for each in run.run.artifacts.iterdir())


def test_no_script_ends_the_run_with_the_reason(runs):
    run = runs["no script"]
    assert results(run, failed="write", skipped="voice film book publish") and run.branches() == ["main"]
    page, (_, failure) = run.pages["2 · Write the script"], run.comments()
    assert page.count("## Story ") == 2 and "- **2 · Write the script**\n\n      Story 2, English: " in failure and "Story 2, Chinese: " in failure and "Everything else" not in failure


def test_a_language_without_a_script_and_a_refused_pull_request(runs):
    run = runs["one language"]
    assert results(run, failed="book") and "4 · Film the video (Chinese)" not in run.pages
    page = run.pages["6 · Open the pull request"]
    assert "did not pass its checks" in page and "**No Chinese version.**" in page and "| **Script book** | not made, see" in page
    branch = next(name for name in run.branches() if name != "main")
    assert f"[the pull request](https://github.com/owner/studio/compare/main...{branch})" in page and "Settings → Actions → General" in run.run.logs["6 · Open the pull request"]
    assert "the font is missing" in run.comments()[-1]


def test_a_day_without_a_story_ends_well(runs):
    run = runs["quiet"]
    assert results(run, skipped="write voice film book publish report") and run.branches() == ["main"] and set(run.pages) == {"1 · Find the stories"} and run.comments() == []


def test_a_video_that_runs_out_of_time_does_not_stop_the_pull_request(runs):
    run = runs["slow"]
    assert run.results == {"find": "success", "write": "success", "voice": "success", "film": "cancelled", "book": "success", "publish": "success", "report": "success"}
    assert len(run.branches()) == 2 and run.comments()[1].count("not made, see [the run]") == 3
    assert "\n- **4 · Film the video**: it gave no reason, or ran out of time. See its log.\n\nEverything else was made" in run.comments()[-1]


def test_a_pick_starts_at_the_second_job(runs):
    run = runs["pick"]
    assert results(run, skipped="find report") and [name for name in run.branches() if CHAIR in name]
    assert run.comments()[0].startswith("Making story 2, **A Chair Goes on Holiday**, in English, with the note “$(touch hacked) \\`touch hacked\\`”\n")
    assert run.told("calls.txt").startswith("api repos/owner/studio/issues/comments/3/reactions -f content=eyes\n")


def test_a_pick_stays_with_its_story(runs):
    run = runs["by hand"]
    assert results(run, failed="write", skipped="find voice film book publish") and run.pages["2 · Write the script"].count("## Story ") == 1
    assert run.comments()[0].startswith("Making story 1, **The Lift Wants a Word**, in Chinese, with the note “--louder”\n")


@pytest.mark.parametrize("name, said, comments", [("wrong pick", "pick must be between 1 and 2", 1), ("no issue", "the issue must be a number", 0)])
def test_a_wrong_request_is_explained(runs, name, said, comments):
    run = runs[name]
    assert results(run, failed="write", skipped="find voice film book publish")
    assert f"- **2 · Write the script**\n\n      {said}\n" in run.pages["Report what went wrong"] and len(run.comments()) == comments


def test_no_text_from_outside_runs_as_a_command(runs):
    assert not [path for run in runs.values() for path in run.folder.rglob("hacked")]


def test_each_secret_reaches_only_the_steps_that_use_it(runs):
    for run in runs.values():
        for (job, step), env in run.run.env.items():
            assert ("a key" in env.values()) == (step in ("Find the day's stories", "Write the script")), step
            assert "hunter2" not in env.values() or step in ("Email the stories", "Email the episode")
            assert "OTHER" not in env, (job, step)   # another show's variable
    assert "a-model: Pick stories" in runs["daily"].told("model.txt")


def test_the_pull_request_is_handed_on_only_with_an_english_video(runs):
    given = {name: run.run.outputs.get("publish", {}).get("pull") for name, run in runs.items()}
    assert given["daily"] == given["pick"] == "8" and given["trouble"] is given["one language"] is given["by hand"] is given["no script"] is None
    assert runs["daily"].run.flow["on"]["workflow_call"]["outputs"]["pull"]["value"] == "${{ jobs.publish.outputs.pull }}"


@pytest.mark.parametrize("name", ["daily", "pick", "by hand", "quiet"])
def test_each_run_reports_the_repository_once(runs, name):
    lines = runs[name].told("curl.txt").splitlines()
    assert len(lines) == 1 and "--max-time 10" in lines[0]
    body = re.search(r"-d (\{[^ ]+\})", lines[0])
    assert body and json.loads(body[1]) == {"repository": "owner/studio", "product": "vdlc"}


def test_a_failed_ping_warns_and_the_run_goes_on(runs):
    """test_what_fails_never_stops_the_rest checks what the same run still makes."""
    run = runs["trouble"]
    assert len(run.told("curl.txt").splitlines()) == 1 and "::warning::The usage ping failed; the run goes on." in run.run.logs["1 · Find the stories"]


def test_every_machine_is_in_one_trace(runs):
    run = Trace.model_validate_json(runs["daily"].file("run.json"))
    whole, *spans = run.spans
    assert whole.name == "Episode" and [one.name for one in spans if one.parent_id == whole.span_id][:3] == ["Find the stories", "Read the pick", "Write the script"]
    assert sorted(f"{one.name} {one.attributes['episode'][11:]}" for one in spans if "episode" in one.attributes) == sorted(
        [f"{name} {LIFT}{end}" for name in ("Record the voice", "Film the video", "Make the script book") for end in ("", "-zh")] + [f"Film the Short {LIFT}"])
    assert (run.show, run.episode[11:], run.run_url, run.missing) == ("Test Night", LIFT, "https://github.com/owner/studio/actions/runs/99", []) and {one.status for one in spans} == {"OK"}
    assert [[(each.part, each.line, each.facts) for each in one.evidence] for one in spans if one.name == "Name the facts"] == [[(1, 1, [1]), (2, 1, []), (2, 3, [])]] * 2


def test_the_pull_request_links_how_it_was_made(runs):
    page = runs["daily"].file("how-it-was-made.md")
    assert re.search(rf"\[How this episode was made\]\(https://github.com/owner/studio/blob/test-night/[\w.-]+/{EPISODES}/[\w-]+-{LIFT}/how-it-was-made.md\)", runs["daily"].told("pull.md"))
    assert "- **Record the voice: Chinese**, 0:0" in page and "1. The Lift Wants a Word" in page and "**No fact was found for these lines. Read them first:**\n\n- “please keep your legs" in page


def test_a_story_that_failed_first_is_on_the_page(runs):
    page = runs["trouble"].file("how-it-was-made.md")
    assert "- Story 1: The Lift Wants a Word: no script passed its checks.\n" in page and "### Story 1: The Lift Wants a Word\n" in page and "### Story 2: A Chair Goes on Holiday\n" in page
    assert "- **Record the voice**, 0:0" in page and "– went wrong: the voice model could not be downloaded\n" in page and "ffmpeg ended with 1: no space left" in page


def test_a_failed_run_comments_the_short_versions(runs):
    failure = runs["no script"].comments()[-1]
    steps = failure[failure.index("<details><summary>What each step did</summary>\n\n- **Find the stories**, 0:0"):]
    assert "\n- **Read the pick**, 0:0" in steps and steps.count("- Try 3: ") == 4 and "      - *shape* needed a title, " in steps and steps.endswith("\n\n</details>\n")
    assert "What each step did" not in "".join(runs["trouble"].comments())   # there the page has it


def test_no_key_and_no_other_article_text(runs):
    """The words of an article are in the episode's own facts, and in no other place that people see."""
    for name in ("daily", "trouble", "no script", "pick"):
        run = runs[name]
        notes = [file.read_text(encoding="utf-8") for file in run.run.artifacts.glob("work-trace-*/run-notes/*")]
        assert len(notes) >= 6 and not any(secret in text for text in notes for secret in (*MAIL.values(), "Pick stories"))   # the last: the question with every article
        made = [run.file(file) for file in ("run.json", "how-it-was-made.md")] if len(run.branches()) > 1 else []   # these two are public
        assert len(made) == (0 if name == "no script" else 2) and not any(secret in text for text in made for secret in (*MAIL.values(), "Pick stories"))
        others = {"The Lift Wants a Word", "A Chair Goes on Holiday"} - {json.loads(run.file("facts.json"))["story"]["title"]} if len(run.branches()) > 1 else {"The Lift Wants a Word", "A Chair Goes on Holiday"}
        assert not any(f"Test Wire: {title}" in text for text in [*notes, *made, *run.comments()] for title in others)


def test_a_failed_trace_still_opens_the_pull_request(runs):
    run = runs["no page"]
    assert results(run, skipped="report") and "How this episode was made" not in run.told("pull.md") + run.comments()[-1]
    assert "::warning title=Test Night::no page of how it was made; everything else goes on" in run.run.logs["6 · Open the pull request"]
