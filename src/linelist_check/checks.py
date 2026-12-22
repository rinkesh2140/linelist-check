"""Validation rules for a piping line list."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

REQUIRED = ["line_no", "service", "size_in", "spec", "design_pressure", "design_temp"]

# Example format: 6"-P-1001-A1A  (size-service-number-spec). Override with --pattern.
DEFAULT_LINE_PATTERN = r'^\d+(\.\d+)?"?-[A-Z]{1,4}-\d{3,5}-[A-Z0-9]{2,5}$'

# Numeric limits (inclusive) applied to columns that exist.
DEFAULT_RANGES = {
    "size_in": (0.125, 120.0),
    "design_pressure": (0.0, 1000.0),   # barg
    "design_temp": (-270.0, 1000.0),    # degC
}


@dataclass(frozen=True)
class Issue:
    row: int  # 1-based data row (header is row 0); 0 means file level
    column: str
    message: str

    def __str__(self) -> str:
        where = f"row {self.row}" if self.row else "file"
        col = f" [{self.column}]" if self.column else ""
        return f"{where}{col}: {self.message}"


def read_rows(path: Path) -> List[Dict[str, str]]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        reader.fieldnames = [(f or "").strip().lower() for f in (reader.fieldnames or [])]
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in reader]


def validate(
    rows: List[Dict[str, str]],
    line_pattern: str = DEFAULT_LINE_PATTERN,
    allowed: Optional[Dict[str, List[str]]] = None,
    ranges: Optional[Dict[str, tuple]] = None,
) -> List[Issue]:
    """Return a list of issues; empty means the line list is clean."""
    issues: List[Issue] = []
    if not rows:
        return [Issue(0, "", "no data rows")]
    missing = [c for c in REQUIRED if c not in rows[0]]
    if missing:
        return [Issue(0, c, "required column missing") for c in missing]
    allowed = {k.lower(): v for k, v in (allowed or {}).items()}
    ranges = DEFAULT_RANGES if ranges is None else ranges
    rx = re.compile(line_pattern)
    seen: Dict[str, int] = {}
    for i, row in enumerate(rows, 1):
        for col in REQUIRED:
            if not row.get(col):
                issues.append(Issue(i, col, "empty"))
        ln = row.get("line_no", "")
        if ln:
            if not rx.match(ln):
                issues.append(Issue(i, "line_no", f"{ln!r} does not match the line-number pattern"))
            key = ln.upper()
            if key in seen:
                issues.append(Issue(i, "line_no", f"duplicate of row {seen[key]}"))
            else:
                seen[key] = i
        for col, (lo, hi) in ranges.items():
            val = row.get(col, "")
            if not val:
                continue
            try:
                num = float(val)
            except ValueError:
                issues.append(Issue(i, col, f"{val!r} is not a number"))
                continue
            if not lo <= num <= hi:
                issues.append(Issue(i, col, f"{num:g} outside {lo:g}..{hi:g}"))
        for col, values in allowed.items():
            val = row.get(col, "")
            if val and val not in values:
                issues.append(Issue(i, col, f"{val!r} not in allowed values {values}"))
        # The size at the start of the line number should match the size_in column.
        size = row.get("size_in", "")
        m = _LEADING_SIZE.match(ln) if ln else None
        if m and size:
            try:
                in_number = _size_value(m.group(1))
                in_column = _size_value(size)
            except (ValueError, ZeroDivisionError):
                in_number = in_column = None
            if in_number is not None and abs(in_number - in_column) > 1e-9:
                issues.append(Issue(i, "size_in", f"{size!r} does not match the size {m.group(1)!r} in line_no {ln!r}"))
        # The spec at the end of the line number should match the spec column.
        spec = row.get("spec", "")
        t = _TRAILING_SPEC.search(ln) if ln else None
        if t and spec and t.group(1).upper() != spec.upper():
            issues.append(Issue(i, "spec", f"{spec!r} does not match the spec {t.group(1)!r} at the end of line_no {ln!r}"))
    return issues


# Size at the start of a line number: 6, 1.5, 3/4, 1-1/2, optionally followed by a quote.
_LEADING_SIZE = re.compile(r'^\s*(\d+-\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)\s*"?\s*-')


# Spec at the end of a line number: the last dash-separated part, e.g. A1A in 6"-P-1001-A1A.
_TRAILING_SPEC = re.compile(r"-(?=[A-Za-z0-9]*[A-Za-z])([A-Za-z0-9]{2,5})\s*$")


def _size_value(text: str) -> float:
    """Turn '6', '1.5', '3/4' or '1-1/2' into a float."""
    text = text.strip().rstrip('"').strip()
    whole = 0.0
    if "-" in text:
        w, _, text = text.partition("-")
        whole = float(w)
    if "/" in text:
        num, _, den = text.partition("/")
        return whole + float(num) / float(den)
    return whole + float(text)
