"""Command line entry point for mdtoc."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import MissingMarkersError, plan

EXIT_OK = 0
EXIT_STALE = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mdtoc",
        description="Refresh the table of contents block in markdown files.",
    )
    parser.add_argument("paths", nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--check", action="store_true", help="exit 1 when a block is stale")
    parser.add_argument("--dry-run", action="store_true", help="print the result instead of writing")
    parser.add_argument("--min-level", type=int, default=1, metavar="N", help="lowest heading level to include")
    parser.add_argument("--max-level", type=int, default=3, metavar="N", help="highest heading level to include")
    return parser


def run(args: argparse.Namespace) -> int:
    status = EXIT_OK
    for path in args.paths:
        try:
            report, updated = plan(path, args.min_level, args.max_level)
        except MissingMarkersError:
            print(f"{path}: no toc markers found", file=sys.stderr)
            status = EXIT_ERROR
            continue
        except (OSError, UnicodeDecodeError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            status = EXIT_ERROR
            continue
        if args.dry_run:
            sys.stdout.write(updated)
            continue
        if args.check:
            if report.changed:
                print(f"{path}: stale ({report.count} headings)", file=sys.stderr)
                status = max(status, EXIT_STALE)
            continue
        if report.changed:
            path.write_text(updated, encoding="utf-8")
            print(f"{path}: refreshed ({report.count} headings)")
        else:
            print(f"{path}: up to date")
    return status


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.min_level < 1 or args.max_level > 6 or args.min_level > args.max_level:
        print("mdtoc: heading levels must satisfy 1 <= min <= max <= 6", file=sys.stderr)
        return EXIT_ERROR
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
