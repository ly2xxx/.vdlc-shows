"""The engine's commands, run from the root of the studio's repository.

    python -m vdlc_shows check --show shows/my-show   # what is there and what is missing
    python -m vdlc_shows mail --show shows/my-show --subject "..." --body-file report.md --attach book.pdf
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import settings   # what only one command needs is imported by that command


def _check(args: argparse.Namespace) -> int:
    from . import check
    report = check.run(args.show)
    report.emit()
    return 1 if report.failed else 0


def _mail(args: argparse.Namespace) -> int:
    from . import mail
    mail.send(settings.load(args.show), args.subject, args.body_file, args.attach)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vdlc_shows", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, run, text: str) -> argparse.ArgumentParser:
        out = commands.add_parser(name, help=text)
        out.add_argument("--show", type=Path, required=True, help="the show's folder")
        out.set_defaults(run=run)
        return out

    command("check", _check, "say what is there and what is missing in a show's folder")
    post = command("mail", _mail, "send an email, when the MAIL_* settings are there")
    post.add_argument("--subject", required=True)
    post.add_argument("--body-file", type=Path, required=True)
    post.add_argument("--attach", type=Path, action="append", default=[])
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (OSError, ValueError) as error:   # a file that is missing or damaged, or a show that isn't right
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
