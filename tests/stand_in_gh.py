"""Answers as GitHub's command-line tool would, from the folder STAND_IN_CALLS, and keeps there what it was told.

issue.md is the topics issue's text, comments.md every comment, calls.txt every call. STAND_IN_FAILS with "pull" refuses the pull request, and with "repeat" an earlier one says what its episode told.
"""
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

HERE, ARGS = Path(os.environ["STAND_IN_CALLS"]), sys.argv[1:]
PULLS = [{"head": {"ref": "test-night/a", "repo": {"full_name": "owner/studio"}}, "base": {"repo": {"full_name": "owner/studio"}}, "body": "<!-- test-night-story 2026-12-21 test:1 -->"},
         {"head": {"ref": "test-night/b", "repo": {"full_name": "stranger/studio"}}, "base": {"repo": {"full_name": "owner/studio"}}, "body": "<!-- test-night-story 2026-12-21 test:2 -->"},
         {"head": {"ref": "other/c", "repo": {"full_name": "owner/studio"}}, "base": {"repo": {"full_name": "owner/studio"}}, "body": None}]
if "repeat" in os.environ.get("STAND_IN_FAILS", "").split():   # today's episode told the first story, from another article
    PULLS[0]["body"] += f"\n\n<!-- test-night-about {dt.datetime.now(dt.timezone.utc).date()} " + '{"title":"Going *Up*","logline":"A lift talks.","news":["The Lift Wants a Word, says Everyone"]} -->'
COMMENTS = [{"user": {"login": "stranger"}, "body": "<!-- test-night-story 2026-12-21 test:3 -->"}, {"user": {"login": "github-actions[bot]"}, "body": "Superseded by #6."}]


def fields():
    pairs = [ARGS[n + 1].partition("=") for n, word in enumerate(ARGS) if word in ("-f", "-F")]
    return {name: Path(value[1:]).read_text(encoding="utf-8") if value.startswith("@") else value for name, _, value in pairs}


def ask(answer):
    """The answer through the call's own --jq."""
    print(subprocess.run(["jq", "-r", ARGS[ARGS.index("--jq") + 1]], input=json.dumps(answer), capture_output=True, text=True, check=True).stdout, end="")


assert os.environ.get("GH_TOKEN"), "gh needs a token"
with (HERE / "calls.txt").open("a", encoding="utf-8") as file:
    file.write(" ".join(ARGS).replace("\n", " ") + "\n")
where = ARGS[1] if ARGS[0] == "api" and ARGS[1] != "-X" else ""
if where.startswith("repos/owner/studio/pulls?"):
    ask(PULLS)
elif where.startswith("repos/owner/studio/issues/comments?"):
    ask(COMMENTS)
elif where == "repos/owner/studio":
    ask({"default_branch": "main"})
elif where == "repos/owner/studio/issues":
    (HERE / "issue.md").write_text(fields()["body"], encoding="utf-8")
    ask({"number": 7})
elif where == "repos/owner/studio/issues/7":
    ask({"body": (HERE / "issue.md").read_text(encoding="utf-8")})
elif where == "repos/owner/studio/issues/7/comments":
    with (HERE / "comments.md").open("a", encoding="utf-8") as file:
        file.write(fields()["body"] + "\n=====\n")
elif where == "repos/owner/studio/pulls":
    if "pull" in os.environ.get("STAND_IN_FAILS", ""):
        sys.exit("HTTP 403: GitHub Actions is not permitted to create pull requests")
    (HERE / "pull.md").write_text(fields()["title"] + "\n\n" + fields()["body"], encoding="utf-8")
    ask({"html_url": "https://github.com/owner/studio/pull/8"})
elif ARGS[:2] == ["issue", "list"]:
    print("5\n7")
else:
    assert ARGS[:2] in (["label", "create"], ["issue", "comment"], ["api", "-X"]) or where.endswith("/reactions"), ARGS
