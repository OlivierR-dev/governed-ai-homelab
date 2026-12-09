#!/usr/bin/env python3
"""Validator for architecture decision records whose status must be earned.

A record is a Markdown file named ADR-NNNN-some-slug.md. It starts with a TOML
front matter block between two "+++" lines, then a free Markdown body.

The rules, in short (README.md has the long version):
  - a record is "accepted" only with at least one verification: a read-only
    command, what it printed, and when (a timezone-aware timestamp, on or after
    the decision date, not in the future);
  - a lost rationale is declared ("rationale = 'lost'") and the body then has
    no Rationale section: nobody writes one after the fact;
  - supersession is checked in both directions across the corpus;
  - unknown keys are errors, so a typo cannot silently disable a rule.

Standard library only (tomllib: Python 3.11 or later).

Exit codes: 0 every record is valid, 1 at least one finding,
2 usage error (no record found, unreadable path). An empty corpus is a usage
error, not a success: a validator that checked nothing must not pass.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

STATUSES = ("proposed", "accepted", "superseded", "rejected")
RATIONALES = ("recorded", "lost")

REQUIRED_KEYS = {"id": str, "title": str, "status": str, "date": dt.date, "rationale": str}
OPTIONAL_KEYS = {"supersedes": list, "superseded_by": str, "verification": list}

VERIFICATION_REQUIRED = {"command": str, "read_only": bool, "observed_at": dt.datetime, "observed": str}
VERIFICATION_OPTIONAL = {"expected": str}

ID_RE = re.compile(r"ADR-\d{4}")
FILENAME_RE = re.compile(r"(ADR-\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md")
FENCE = "+++"


@dataclass(frozen=True)
class Finding:
    path: str
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: [{self.rule}] {self.message}"


@dataclass
class Record:
    path: Path
    meta: dict
    body: str

    @property
    def id(self) -> Optional[str]:
        value = self.meta.get("id")
        return value if isinstance(value, str) else None


def _type_name(expected: type) -> str:
    return {str: "string", bool: "boolean", list: "array", dt.date: "date", dt.datetime: "datetime"}[expected]


def _has_type(value: object, expected: type) -> bool:
    # A TOML datetime is also a date in Python: a decision date must be a plain date.
    if expected is dt.date:
        return isinstance(value, dt.date) and not isinstance(value, dt.datetime)
    return isinstance(value, expected)


def parse(path: Path) -> Tuple[Optional[Record], List[Finding]]:
    """Read one file and split front matter from body. Never raises on bad content."""
    where = str(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, [Finding(where, "unreadable", str(exc))]

    lines = text.split("\n")
    if not lines or lines[0].strip() != FENCE:
        return None, [Finding(where, "front-matter", f"the file must start with a '{FENCE}' line")]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == FENCE)
    except StopIteration:
        return None, [Finding(where, "front-matter", f"no closing '{FENCE}' line")]

    try:
        meta = tomllib.loads("\n".join(lines[1:end]))
    except tomllib.TOMLDecodeError as exc:
        return None, [Finding(where, "front-matter", f"invalid TOML: {exc}")]
    return Record(path, meta, "\n".join(lines[end + 1:])), []


def _section(body: str, heading: str) -> Optional[str]:
    """Content of the '## heading' section, or None when the section is absent."""
    match = re.search(rf"^##[ \t]+{re.escape(heading)}[ \t]*$", body, re.MULTILINE | re.IGNORECASE)
    if not match:
        return None
    rest = body[match.end():]
    nxt = re.search(r"^##?[ \t]", rest, re.MULTILINE)
    return (rest[:nxt.start()] if nxt else rest).strip()


def _check_keys(where: str, data: dict, required: dict, optional: dict, prefix: str = "") -> List[Finding]:
    findings = []
    for key in sorted(set(data) - set(required) - set(optional)):
        findings.append(Finding(where, "unknown-key", f"unknown key '{prefix}{key}'"))
    for key in required:
        if key not in data:
            findings.append(Finding(where, "missing-key", f"missing key '{prefix}{key}'"))
    for key, expected in {**required, **optional}.items():
        if key in data and not _has_type(data[key], expected):
            findings.append(Finding(where, "bad-type", f"'{prefix}{key}' must be a {_type_name(expected)}"))
    return findings


def _check_verification(where: str, index: int, item: object, decided: Optional[dt.date],
                        now: dt.datetime) -> List[Finding]:
    prefix = f"verification[{index}]."
    if not isinstance(item, dict):
        return [Finding(where, "bad-type", f"verification[{index}] must be a table")]
    findings = _check_keys(where, item, VERIFICATION_REQUIRED, VERIFICATION_OPTIONAL, prefix)

    for key in ("command", "observed"):
        if isinstance(item.get(key), str) and not item[key].strip():
            findings.append(Finding(where, "verification-empty", f"'{prefix}{key}' is empty"))
    if item.get("read_only") is False:
        findings.append(Finding(where, "verification-read-only",
                                f"'{prefix}command' must be read-only: a check that changes the system proves nothing"))

    observed_at = item.get("observed_at")
    if isinstance(observed_at, dt.datetime):
        if observed_at.tzinfo is None:
            findings.append(Finding(where, "verification-timestamp",
                                    f"'{prefix}observed_at' needs a timezone offset"))
        else:
            if observed_at > now:
                findings.append(Finding(where, "verification-future", f"'{prefix}observed_at' is in the future"))
            if decided is not None and observed_at.date() < decided:
                findings.append(Finding(where, "verification-before-decision",
                                        f"'{prefix}observed_at' predates the decision date"))
    return findings


def check_record(record: Record, now: dt.datetime) -> List[Finding]:
    """Rules that need only the record itself."""
    where = str(record.path)
    meta = record.meta
    findings = _check_keys(where, meta, REQUIRED_KEYS, OPTIONAL_KEYS)

    name = FILENAME_RE.fullmatch(record.path.name)
    if not name:
        findings.append(Finding(where, "file-name", "the file name must look like ADR-0001-short-slug.md"))
    if record.id is not None:
        if not ID_RE.fullmatch(record.id):
            findings.append(Finding(where, "id-format", f"id '{record.id}' must look like ADR-0001"))
        elif name and name.group(1) != record.id:
            findings.append(Finding(where, "id-file-name", f"id '{record.id}' does not match the file name"))

    if isinstance(meta.get("title"), str) and not meta["title"].strip():
        findings.append(Finding(where, "missing-key", "'title' is empty"))

    status = meta.get("status")
    if isinstance(status, str) and status not in STATUSES:
        findings.append(Finding(where, "status", f"status '{status}' is not one of {', '.join(STATUSES)}"))

    decided = meta.get("date") if _has_type(meta.get("date"), dt.date) else None
    if decided is not None and decided > now.date():
        findings.append(Finding(where, "date", "the decision date is in the future"))

    rationale = meta.get("rationale")
    section = _section(record.body, "Rationale")
    if isinstance(rationale, str):
        if rationale not in RATIONALES:
            findings.append(Finding(where, "rationale", f"rationale '{rationale}' is not one of {', '.join(RATIONALES)}"))
        elif rationale == "recorded" and not section:
            findings.append(Finding(where, "rationale-missing",
                                    "rationale = 'recorded' needs a non-empty '## Rationale' section"))
        elif rationale == "lost" and section is not None:
            findings.append(Finding(where, "rationale-invented",
                                    "rationale = 'lost' forbids a '## Rationale' section: declare the loss, do not rebuild it"))

    verifications = meta.get("verification", [])
    if isinstance(verifications, list):
        for index, item in enumerate(verifications):
            findings.extend(_check_verification(where, index, item, decided, now))
        if status == "accepted" and not verifications:
            findings.append(Finding(where, "verification-missing",
                                    "an accepted record needs at least one [[verification]]: without proof, it stays proposed"))

    has_successor = "superseded_by" in meta
    if status == "superseded" and not has_successor:
        findings.append(Finding(where, "superseded-by-missing", "a superseded record must name its successor in 'superseded_by'"))
    if has_successor and status != "superseded":
        findings.append(Finding(where, "superseded-by-status", "'superseded_by' is only allowed when status is 'superseded'"))
    return findings


def check_corpus(records: List[Record]) -> List[Finding]:
    """Rules across records: unique ids, supersession links in both directions."""
    findings = []
    by_id: Dict[str, Record] = {}
    for record in records:
        if record.id is None:
            continue
        if record.id in by_id:
            findings.append(Finding(str(record.path), "duplicate-id",
                                    f"id '{record.id}' is already used by {by_id[record.id].path.name}"))
        else:
            by_id[record.id] = record

    for record in by_id.values():
        where = str(record.path)
        successor_id = record.meta.get("superseded_by")
        if isinstance(successor_id, str):
            successor = by_id.get(successor_id)
            if successor is None:
                findings.append(Finding(where, "superseded-by-unknown", f"successor '{successor_id}' is not in the corpus"))
            elif record.id not in _as_list(successor.meta.get("supersedes")):
                findings.append(Finding(where, "supersession-mismatch",
                                        f"successor '{successor_id}' does not list '{record.id}' in 'supersedes'"))

        for old_id in _as_list(record.meta.get("supersedes")):
            old = by_id.get(old_id)
            if old is None:
                findings.append(Finding(where, "supersedes-unknown", f"superseded record '{old_id}' is not in the corpus"))
            elif old.meta.get("superseded_by") != record.id:
                findings.append(Finding(where, "supersession-mismatch",
                                        f"'{old_id}' does not name '{record.id}' in 'superseded_by'"))
    return findings


def _as_list(value: object) -> list:
    return value if isinstance(value, list) else []


def collect(paths: Iterable[str]) -> Tuple[List[Path], List[str]]:
    """Files to check: explicit files as given, ADR-*.md under directories."""
    files, errors = [], []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.rglob("ADR-*.md")))
        elif path.is_file():
            files.append(path)
        else:
            errors.append(f"not found: {raw}")
    return files, errors


def validate(files: List[Path], now: Optional[dt.datetime] = None) -> List[Finding]:
    now = now or dt.datetime.now(dt.timezone.utc)
    findings, records = [], []
    for path in files:
        record, problems = parse(path)
        findings.extend(problems)
        if record is not None:
            records.append(record)
            findings.extend(check_record(record, now))
    findings.extend(check_corpus(records))
    return findings


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate ADR files whose status must be earned.")
    parser.add_argument("paths", nargs="+", help="ADR files or directories holding them")
    args = parser.parse_args(argv)

    files, errors = collect(args.paths)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if errors:
        return 2
    if not files:
        print("error: no ADR-*.md file found: an empty corpus is not a valid one", file=sys.stderr)
        return 2

    findings = validate(files)
    for finding in findings:
        print(finding)
    print(f"{len(files)} record(s), {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
