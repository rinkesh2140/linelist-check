"""Command line interface."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Dict, List, Optional

from . import __version__
from .checks import DEFAULT_LINE_PATTERN, Issue, read_rows, validate


def _parse_allowed(items: List[str]) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for item in items:
        col, sep, vals = item.partition("=")
        if not sep or not vals:
            raise SystemExit(f"error: --allow expects COLUMN=v1,v2 (got {item!r})")
        out[col.strip().lower()] = [v.strip() for v in vals.split(",")]
    return out


def write_report(path: Path, issues: List[Issue]) -> None:
    """Write issues to a CSV with columns row, column, message."""
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["row", "column", "message"])
        for issue in issues:
            writer.writerow([issue.row if issue.row else "", issue.column, issue.message])


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="linelist-check", description="Validate a piping line list CSV.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("csv", type=Path, help="line list CSV file")
    p.add_argument("--pattern", default=DEFAULT_LINE_PATTERN, help="regex for line_no")
    p.add_argument("--allow", action="append", default=[], metavar="COL=v1,v2",
                   help="allowed values for a column, e.g. --allow spec=A1A,B2B (repeatable)")
    p.add_argument("--report-csv", type=Path, metavar="PATH",
                   help="also write the issues to a CSV (row, column, message)")
    args = p.parse_args(argv)
    if not args.csv.is_file():
        print(f"error: not a file: {args.csv}", file=sys.stderr)
        return 2
    if args.report_csv is not None and args.report_csv.resolve() == args.csv.resolve():
        print("error: --report-csv must not be the line list file", file=sys.stderr)
        return 2
    issues = validate(read_rows(args.csv), args.pattern, _parse_allowed(args.allow))
    for issue in issues:
        print(issue)
    print(f"{len(issues)} issue(s) found" if issues else "OK: no issues found")
    if args.report_csv is not None:
        try:
            write_report(args.report_csv, issues)
        except OSError as exc:
            print(f"error: could not write report: {exc}", file=sys.stderr)
            return 2
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
