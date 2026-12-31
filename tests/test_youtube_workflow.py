"""vdlc-github-youtube.yml and templates/youtube.yml: who may ask, what gets the keys, and the script that finds the episode, run with a stand-in gh."""
from __future__ import annotations

import json
import os
import re
import subprocess
import zipfile
from pathlib import Path

import pytest
import yaml
from actions import Expression, fill, load, pairs

from vdlc_shows.youtube import asked

ROOT = Path(__file__).resolve().parents[1]
FILE, COPY = ROOT / ".github/workflows/vdlc-github-youtube.yml", ROOT / "templates/youtube.yml"
FLOW, TEMPLATE = load(FILE), load(COPY)
JOB, CALL = FLOW["jobs"]["post"], TEMPLATE["jobs"]["youtube"]
STEPS = {step["name"]: step for step in JOB["steps"]}
NAME = "2026-12-22-kettle"
GH = """#!/usr/bin/env python3
import json, os, subprocess, sys
folder, words = os.environ["GH"], sys.argv[2:]
with open(f"{folder}/asked", "a") as file: file.write(" ".join(words) + "\\n")
path = words[0].split("?")[0].split("/", 3)[3]
if path.endswith("/zip"): sys.stdout.buffer.write(open(f"{folder}/zip", "rb").read()); sys.exit()
if path.endswith("/reactions"): sys.exit()
text = open(f"{folder}/{path.replace('/', '_')}").read()
if "--jq" in words: text = subprocess.run(["jq", "-r", words[words.index("--jq") + 1]], input=text, text=True, capture_output=True, check=True).stdout
print(text, end="")
"""


def comment(body="/publish", who="OWNER", title="My Show: The Kettle", pull={"url": "x"}):
    return {"event_name": "issue_comment", "event": {"issue": {"number": 7, "title": title, "pull_request": pull}, "comment": {"body": body, "author_association": who}}}


@pytest.mark.parametrize("github, runs", [
    ({"event_name": "workflow_dispatch", "event": {}}, True), (comment(), True), (comment("/publish public"), True), (comment(who="COLLABORATOR"), True), (comment(who="CONTRIBUTOR"), False),
    (comment(who="NONE"), False), (comment("please /publish"), False), (comment(title="Another Show: The Kettle"), False), (comment(title="Fix My Show: x"), False), (comment(pull=None), False)])
def test_who_can_ask(github, runs):
    assert bool(Expression(CALL["if"], {"github": github}).value()) == runs


def test_the_template_hands_on_all_that_the_workflow_takes_and_no_more_rights():
    call = FLOW["on"]["workflow_call"]
    assert CALL["uses"] == "ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-youtube.yml@COMMIT" and set(CALL["with"]) == set(call["inputs"]) and set(CALL["secrets"]) == set(call["secrets"])
    assert CALL["secrets"]["YOUTUBE_TOKEN"] == "${{ secrets.YOUTUBE_TOKEN_MY_SHOW }}" and set(TEMPLATE["on"]) == {"workflow_dispatch", "issue_comment"}
    assert CALL["permissions"] == JOB["permissions"] == {"actions": "read", "contents": "read", "pull-requests": "write"} and FLOW["permissions"] == TEMPLATE["permissions"] == {"contents": "read"}
    group = CALL["concurrency"]
    assert group["cancel-in-progress"] is False and fill(group["group"], {"github": comment(), "inputs": {}}) == "my-show-youtube-7"
    assert fill(group["group"], {"github": {"event": {}}, "inputs": {"pull": "9"}}) == "my-show-youtube-9"


def test_only_one_step_has_the_keys_and_no_script_holds_outside_text():
    assert [name for name, step in STEPS.items() if "secrets." in str(step)] == ["Post it"]
    assert not any("${{" in step.get("run", "") for step in JOB["steps"])
    pins = set(re.findall(r"uses: (actions/.*)", FILE.read_text(encoding="utf-8")))
    assert pins == {"actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0", "actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0"} and STEPS["Say why it failed"]["if"] == "failure()"


def git(where, *words):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=where, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def studio(tmp_path):
    """A studio whose pull request 7 has an episode that the default branch doesn't have."""
    source, work, gh = tmp_path / "source", tmp_path / "work", tmp_path / "gh"
    for folder in (source, gh, tmp_path / "bin", tmp_path / "temp"):
        folder.mkdir()
    git(source, "init", "-qb", "main")
    git(source, "commit", "-qm", "start", "--allow-empty")
    git(source, "switch", "-qc", "episode")
    (source / "shows/my/episodes" / NAME).mkdir(parents=True)
    (source / "shows/my/episodes" / NAME / "script.json").write_text("{}")
    (source / "other.txt").write_text("code from the pull request")
    git(source, "add", ".")
    git(source, "commit", "-qm", "episode")
    git(source, "update-ref", "refs/pull/7/head", "HEAD")
    git(source, "switch", "-q", "main")
    git(tmp_path, "clone", "-q", str(source), str(work))
    pull(gh)
    (gh / "pulls_7_commits").write_text(json.dumps([{"commit": {"message": "Episode: Kettle\n\nFrom #3. Run: https://github.com/me/studio/actions/runs/55"}}, {"commit": {"message": "a fix"}}]))
    artifacts(gh, {"id": 1, "name": f"test-night-{NAME}-book-en", "expired": False}, {"id": 2, "name": f"test-night-{NAME}-video-en", "expired": False}, {"id": 3, "name": f"test-night-{NAME}-video-zh", "expired": False})
    with zipfile.ZipFile(gh / "zip", "w") as file:
        file.writestr(f"test-night-{NAME}.mp4", "film")
        file.writestr(f"test-night-{NAME}-short.mp4", "upright")
    (tmp_path / "bin/gh").write_text(GH)
    (tmp_path / "bin/gh").chmod(0o755)
    return tmp_path


def pull(gh, ref=f"test-night/{NAME}-4.1", repo="me/studio"):
    (gh / "pulls_7").write_text(json.dumps({"head": {"ref": ref, "repo": {"full_name": repo}}}))


def artifacts(gh, *these):
    (gh / "actions_runs_55_artifacts").write_text(json.dumps({"artifacts": these}))


def find(studio, **env):
    out = studio / "output"
    out.write_text("")
    env = {"PATH": f"{studio / 'bin'}:{os.environ['PATH']}", "HOME": str(studio), "GH": str(studio / "gh"), "RUNNER_TEMP": str(studio / "temp"), "GITHUB_OUTPUT": str(out), "SHOW": "shows/my", "SHOW_NAME": "Test Night",
           "SHOW_PREFIX": "test-night", "REPO": "me/studio", "PULL": "7", "COMMENT_ID": "12"} | env
    done = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", STEPS["Get the episode and its video"]["run"]], cwd=studio / "work", env=env, capture_output=True, text=True)
    return done.returncode, dict(line.split("=", 1) for line in out.read_text().splitlines())


def test_it_gets_the_episode_and_the_video_of_its_own_run(studio):
    code, out = find(studio)
    assert code == 0 and out == {"folder": f"shows/my/episodes/{NAME}", "video": f"{studio}/temp/test-night-{NAME}.mp4"} and Path(out["video"]).read_text() == "film"
    assert (studio / "work" / out["folder"] / "script.json").is_file() and not (studio / "work/other.txt").exists()   # only the episode, never the pull request's code
    asked = (studio / "gh/asked").read_text()
    assert "artifacts/2/zip" in asked and "comments/12/reactions" in asked


def test_an_older_run_kept_all_in_one_file(studio):
    artifacts(studio / "gh", {"id": 9, "name": f"test-night-{NAME}", "expired": False})
    assert find(studio)[0] == 0 and "artifacts/9/zip" in (studio / "gh/asked").read_text()


@pytest.mark.parametrize("change, said", [
    (lambda gh: pull(gh, ref="another-show/2026-12-22-kettle-4.1"), "not a pull request with an episode of Test Night"), (lambda gh: pull(gh, ref="test-night/../x-4.1"), "not a pull request"),
    (lambda gh: pull(gh, repo="stranger/studio"), "not a pull request"), (lambda gh: pull(gh, ref="test-night/2026-12-23-tea-4.1"), "has no English episode"),
    (lambda gh: (gh / "pulls_7_commits").write_text('[{"commit": {"message": "x Run: https://github.com/stranger/studio/actions/runs/55"}}]'), "doesn't say which run"),
    (lambda gh: artifacts(gh), "kept no English video"), (lambda gh: artifacts(gh, {"id": 2, "name": f"test-night-{NAME}-video-en", "expired": True}), "for 30 days")])
def test_what_it_cannot_post_it_explains(studio, change, said):
    change(studio / "gh")
    code, out = find(studio)
    assert code != 0 and said in out["problem"] and "video" not in out


@pytest.mark.parametrize("env", [{"COMMENT": "/publish refilm"}, {"COMMENT": "/publish public refilm Tea\r\nrefilm"}, {"COMMENT": "/publish refilm public"}, {"REFILM": "true"}])
def test_filming_again_needs_no_video(studio, env):
    artifacts(studio / "gh")
    assert find(studio, **env) == (0, {"folder": f"shows/my/episodes/{NAME}", "film": "true"})


@pytest.mark.parametrize("comment", ["/publish", "/publish A refilm of tea", "/publish\nrefilm", "/publish refilmed"])
def test_other_replies_do_not_film(studio, comment):
    assert "film" not in find(studio, COMMENT=comment)[1]


SHORT = {"id": 4, "name": f"test-night-{NAME}-short-en", "expired": False}
VIDEO = {"id": 2, "name": f"test-night-{NAME}-video-en", "expired": False}
BARE = [("/publish", VIDEO), ("/publish public", VIDEO), ("/publish short", SHORT), ("/publish refilm", None)]


def test_a_new_episode_takes_its_short_along(studio):
    artifacts(studio / "gh", {"id": 2, "name": f"test-night-{NAME}-video-en", "expired": False}, SHORT)
    code, out = find(studio)
    assert code == 0 and set(out) == {"folder", "video", "short"} and Path(out["short"]).name == f"test-night-{NAME}-short.mp4" and Path(out["short"]).read_text() == "upright" and Path(out["video"]).read_text() == "film"


@pytest.mark.parametrize("env", [{"COMMENT": "/publish short"}, {"COMMENT": "/publish short public A title"}, {"COMMENT": "/publish public short\r\nthanks"}, {"SHORT": "true"}])
def test_for_the_short_only_its_own_file_is_needed(studio, env):
    artifacts(studio / "gh", SHORT)
    code, out = find(studio, **env)
    assert code == 0 and set(out) == {"folder", "short"}


def test_a_full_stop_after_short_public_does_not_add_a_video(studio):
    artifacts(studio / "gh", SHORT)
    code, out = find(studio, COMMENT="/publish short public.")
    assert (code, out) == find(studio, COMMENT="/publish short public") and code == 0 and set(out) == {"folder", "short"}
    assert out["folder"] == f"shows/my/episodes/{NAME}" and Path(out["short"]).name == f"test-night-{NAME}-short.mp4"


def test_a_full_stop_after_refilm_needs_no_video(studio):
    artifacts(studio / "gh")
    assert find(studio, COMMENT="/publish refilm.") == find(studio, COMMENT="/publish refilm") == (0, {"folder": f"shows/my/episodes/{NAME}", "film": "true"})


def same(studio, bare, marks, artifact):
    artifacts(studio / "gh", *([artifact] if artifact else []))
    assert asked(bare + marks) == asked(bare) and find(studio, COMMENT=bare + marks) == find(studio, COMMENT=bare)


@pytest.mark.parametrize("bare, artifact", BARE)
@pytest.mark.parametrize("mark", list(".,;:!?"))
def test_one_punctuation_mark_after_each_command_word_matches_python(studio, bare, artifact, mark):
    same(studio, bare, mark, artifact)


@pytest.mark.parametrize("bare, artifact", BARE)
@pytest.mark.parametrize("marks", ["..", ",,", ".;", ":!", "??", ".:!?"])
def test_several_punctuation_marks_after_a_command_word_match_python(studio, bare, artifact, marks):
    same(studio, bare, marks, artifact)


@pytest.mark.parametrize("comment", [
    "/publish. short.", "/publish. public, short! refilm.", "/publish Short", "/publish REFILM.", "/publish public. Short, Tea", "/publish short.\r\nrefilm", "/publish Tea. short.",
    "/publish refilm.x", "/publish short.ly", "/publish publicity. short", "/publish .short", "/publish public . short"])
def test_the_shell_and_python_choose_the_same_video(studio, comment):
    artifacts(studio / "gh", VIDEO, SHORT)
    want, (code, out) = asked(comment), find(studio, COMMENT=comment)
    assert code == 0 and set(out) - {"folder"} == ({"film"} if want.refilm else {"short"} if want.short else {"short", "video"})


@pytest.mark.parametrize("these", [[], [SHORT | {"expired": True}]])
def test_a_short_that_is_gone_can_be_filmed_again(studio, these):
    artifacts(studio / "gh", *these)
    code, out = find(studio, COMMENT="/publish short")
    assert code != 0 and '"/publish short refilm"' in out["problem"]
    for comment in ("/publish short refilm", "/publish refilm short public", "/publish short public refilm Tea"):
        assert find(studio, COMMENT=comment) == (0, {"folder": f"shows/my/episodes/{NAME}", "film": "true"})


def test_a_short_that_does_not_arrive_does_not_stop_the_episode(studio):
    artifacts(studio / "gh", {"id": 2, "name": f"test-night-{NAME}-video-en", "expired": False}, SHORT)
    with zipfile.ZipFile(studio / "gh/zip", "w") as file:
        file.writestr(f"test-night-{NAME}.mp4", "film")
    code, out = find(studio)
    assert code == 0 and set(out) == {"folder", "video"}


@pytest.mark.parametrize("env, words", [
    ({"COMMENT": "/publish short", "SHORT_VIDEO": "s.mp4"}, "--comment=/publish short --short-video s.mp4"), ({"VIDEO": "v.mp4", "SHORT_VIDEO": "s.mp4"}, "--video v.mp4 --short-video s.mp4"),
    ({"SHORT": "true", "PUBLIC": "true", "SHORT_VIDEO": "s.mp4"}, "--public --short --short-video s.mp4"), ({"COMMENT": "/publish public A title.", "VIDEO": "v.mp4"}, "--comment=/publish public A title. --video v.mp4")])
def test_the_command_gets_the_wish_and_the_files(tmp_path, env, words):
    (tmp_path / "python").write_text('#!/bin/sh\necho "$@" > "$OUT"\n')
    (tmp_path / "python").chmod(0o755)
    names = {name: "" for name in STEPS["Post it"]["env"] if not name.startswith("YOUTUBE_")}
    env = names | {"PATH": f"{tmp_path}:{os.environ['PATH']}", "OUT": str(tmp_path / "out"), "SHOW": "shows/my", "FOLDER": "f", "RUNNER_TEMP": str(tmp_path), "GITHUB_STEP_SUMMARY": str(tmp_path / "page")} | env
    (tmp_path / "youtube.md").write_text("done")
    subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", STEPS["Post it"]["run"]], cwd=tmp_path, env=env, check=False, capture_output=True)
    assert words in (tmp_path / "out").read_text()


def test_a_merged_episode_is_the_default_branchs(studio):
    here = studio / "work/shows/my/episodes" / NAME
    here.mkdir(parents=True)
    (here / "script.json").write_text("corrected")
    assert find(studio)[0] == 0 and (here / "script.json").read_text() == "corrected"


def test_an_episode_without_a_pull_request_goes_by_its_name(studio):
    here = studio / "work/shows/my/episodes/2026-12-20-tea"
    here.mkdir(parents=True)
    (here / "script.json").write_text("{}")
    assert find(studio, PULL="", EPISODE="2026-12-20-tea", COMMENT_ID="") == (0, {"folder": "shows/my/episodes/2026-12-20-tea", "film": "true"})
    for name in ("", "2026-12-20-none", "../../my", "2026-12-20-tea/.."):
        code, out = find(studio, PULL="", EPISODE=name, COMMENT_ID="")
        assert code != 0 and "folder name" in out["problem"]


def test_a_pull_request_is_a_number(studio):
    code, out = find(studio, PULL="7; ls")
    assert code != 0 and "must be a number" in out["problem"]


def daily():
    """templates/show.yml with its YouTube job switched on, as its comment says."""
    head, _, rest = (ROOT / "templates/show.yml").read_text(encoding="utf-8").partition("  # youtube:\n")
    return yaml.safe_load(head + "  youtube:\n" + re.sub(r"^  # ", "  ", rest, flags=re.M))["jobs"]


@pytest.mark.parametrize("pull, wanted", [("8", True), ("", False)])
def test_the_daily_run_uploads_its_english_video_private(pull, wanted):
    job = daily()["youtube"]
    here = {"status": "success", "needs": {"show": {"result": "failure", "outputs": {"pull": pull}}}, "github": {"event": {}}}   # a book that failed fails the show, not this
    assert job["needs"] == "show" and fill(job["if"], here) == wanted
    assert (job["uses"], job["permissions"], job["secrets"]) == (CALL["uses"], CALL["permissions"], CALL["secrets"])
    assert {key: fill(value, here) for key, value in job["with"].items()} == {"show": "shows/my-show", "pull": pull, "public": False}
    if wanted:
        assert fill(job["concurrency"]["group"], here) == fill(CALL["concurrency"]["group"], {"github": {"event": {"issue": {"number": 8}}}, "inputs": {}})


def test_a_pick_is_never_read_as_a_wish_for_youtube():
    """The daily workflow also runs for "/pick 2 public": with a pull request given, that comment says nothing here."""
    github = {"event": {"issue": {"number": 7}, "comment": {"id": 3, "body": "/pick 2 public"}}}
    words = [JOB["env"]["PULL"], JOB["env"]["COMMENT"], STEPS["Get the episode and its video"]["env"]["COMMENT_ID"]]
    assert [fill(word, {"github": github, "inputs": {"pull": "8"}}) for word in words] == ["8", "", ""]
    assert [fill(word, {"github": github, "inputs": {"pull": ""}}) for word in words] == [7, "/pick 2 public", 3]
    assert FILE.read_text(encoding="utf-8").count("github.event.comment.body") == 1


EXPECTED_POST_STEPS = [
    "Get the repository",
    "Get the engine",
    "Prepare the show",
    "Get the episode and its video",
    "See if something has to be drawn",
    "Install ffmpeg and the fonts",
    "Get the voice model",
    "Post it",
    "Answer on the pull request",
    "Say why it failed",
]


def test_the_post_job_installs_only_to_draw():
    assert [step["name"] for step in JOB["steps"]] == EXPECTED_POST_STEPS
    prepare = STEPS["Prepare the show"]
    assert prepare["uses"] == "./.vdlc-engine/.github/actions/prepare"
    assert prepare["with"] == {"show": "${{ inputs.show }}", "variables": "${{ toJSON(vars) }}"}
    draw = STEPS["See if something has to be drawn"]
    assert draw["id"] == "draw"
    assert draw["env"] == {"FILM": "${{ steps.episode.outputs.film }}", "FOLDER": "${{ steps.episode.outputs.folder }}"}
    install = STEPS["Install ffmpeg and the fonts"]
    assert install["if"] == "steps.draw.outputs.tools == 'true'"
    assert install["uses"] == "./.vdlc-engine/.github/actions/prepare"
    assert install["with"] == {"show": "${{ inputs.show }}", "variables": "${{ toJSON(vars) }}", "tools": "true"}
    assert [step["name"] for step in JOB["steps"] if step.get("with", {}).get("tools") == "true"] == ["Install ffmpeg and the fonts"]


@pytest.mark.parametrize("film, cover, expected", [
    ("true", "file", {"tools": "true"}),
    ("", "file", {}),
    ("", "none", {"tools": "true"}),
    ("", "directory", {"tools": "true"}),
])
def test_the_draw_step_writes_tools_only_when_required(tmp_path, film, cover, expected):
    out = tmp_path / "output"
    out.write_text("")
    folder = tmp_path / "episode"
    folder.mkdir()
    if cover == "file":
        (folder / "cover.jpg").write_text("picture")
    elif cover == "directory":
        (folder / "cover.jpg").mkdir()
    env = {**os.environ, "FILM": film, "FOLDER": str(folder), "GITHUB_OUTPUT": str(out)}
    done = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", STEPS["See if something has to be drawn"]["run"]],
        cwd=tmp_path, env=env, capture_output=True, text=True,
    )
    assert done.returncode == 0
    assert pairs(out.read_text()) == expected


@pytest.mark.parametrize("context, expected", [
    ({"steps": {"draw": {"outputs": {"tools": "true"}}}}, True),
    ({"steps": {"draw": {"outputs": {}}}}, False),
])
def test_install_runs_only_when_draw_wrote_tools(context, expected):
    assert Expression(STEPS["Install ffmpeg and the fonts"]["if"], context).value() is expected


@pytest.mark.parametrize("comment", [
    "/publish Refilm",
    "/publish PUBLIC refilm",
    "/publish Short Refilm",
])
def test_a_reply_in_any_case_films(studio, comment):
    artifacts(studio / "gh")
    assert find(studio, COMMENT=comment) == (0, {"folder": f"shows/my/episodes/{NAME}", "film": "true"})


def test_an_upper_case_short_needs_only_the_short(studio):
    artifacts(studio / "gh", SHORT)
    code, out = find(studio, COMMENT="/publish SHORT")
    assert code == 0 and set(out) == {"folder", "short"}
