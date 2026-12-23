"""The engine's commands, run from the root of the studio's repository.

    python -m vdlc_shows check --show shows/my-show   # what is there and what is missing
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _check(args: argparse.Namespace) -> int:
    from . import check   # what only one command needs is imported by that command
    report = check.run(args.show)
    report.emit()
    return 1 if report.failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vdlc_shows", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, run, text: str) -> argparse.ArgumentParser:
        out = commands.add_parser(name, help=text)
        out.add_argument("--show", type=Path, required=True, help="the show's folder")
        out.set_defaults(run=run)
        return out

    command("check", _check, "say what is there and what is missing in a show's folder")
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (OSError, ValueError) as error:   # a file that is missing or damaged, or a show that isn't right
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
