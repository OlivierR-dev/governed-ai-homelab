#!/usr/bin/env python3
"""Check an agent's task report (a pull request description) against its diff.

The report format is section 6 of AGENTS.md: exactly three sections,
"## Changes", "## Verification" and "## Not done".

Rules (each finding makes the exit code 1):
  missing-section          one of the three sections is absent
  unknown-section          a "## " section that is not one of the three
  empty-diff               the diff is empty: nothing to report on
  unreported-change        a file in the diff is not listed under Changes
  claimed-not-in-diff      a file listed under Changes is not in the diff
  verification-no-command  Verification holds no "$ command" line
  verification-no-output   a "$ command" line is not followed by its output
  not-done-empty           Not done is empty (write "Nothing." if it is true)

Usage:
  git diff --name-only origin/main...HEAD | python check_report.py report.md -
  python check_report.py report.md changed-files.txt

Exit codes: 0 report consistent with the diff, 1 at least one finding,
2 usage error (unreadable file). Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Set

SECTIONS = ("Changes", "Verification", "Not done")

HEADING_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*#*[ \t]*$")
CHANGE_RE = re.compile(r"^\s*[-*][ \t]+`([^`]+)`")
COMMAND_RE = re.compile(r"^\s*\$ \S")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


@dataclass(frozen=True)
class Finding:
    rule: str
    message: str

    def __str__(self) -> str:
        return f"[{self.rule}] {self.message}"


def split_sections(report: str) -> Dict[str, List[str]]:
    """Map each "## " heading to the lines below it. Headings inside fences are text."""
    sections: Dict[str, List[str]] = {}
    current: Optional[List[str]] = None
    in_fence = False
    for line in report.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
        heading = None if in_fence else HEADING_RE.match(line)
        if heading:
            current = sections.setdefault(heading.group(1).strip(), [])
        elif current is not None:
            current.append(line)
    return sections


def check_verification(lines: List[str]) -> List[Finding]:
    findings = []
    commands = 0
    for i, line in enumerate(lines):
        if not COMMAND_RE.match(line):
            continue
        commands += 1
        following = lines[i + 1] if i + 1 < len(lines) else ""
        if not following.strip() or COMMAND_RE.match(following) or FENCE_RE.match(following):
            findings.append(Finding("verification-no-output",
                                    f"'{line.strip()}' has no output below it: paste what it printed"))
    if commands == 0:
        findings.append(Finding("verification-no-command",
                                "Verification has no '$ command' line: a claim needs the command that backs it"))
    return findings


def check(report: str, changed: Set[str]) -> List[Finding]:
    findings = []
    sections = split_sections(report.replace("\r\n", "\n"))

    for name in SECTIONS:
        if name not in sections:
            findings.append(Finding("missing-section", f"no '## {name}' section"))
    for name in sections:
        if name not in SECTIONS:
            findings.append(Finding("unknown-section", f"'## {name}' is not one of: {', '.join(SECTIONS)}"))

    if not changed:
        findings.append(Finding("empty-diff",
                                "the diff is empty: comment on the issue instead of opening an empty pull request"))

    if "Changes" in sections:
        claimed = {m.group(1).strip() for m in map(CHANGE_RE.match, sections["Changes"]) if m}
        for path in sorted(changed - claimed):
            findings.append(Finding("unreported-change", f"'{path}' is in the diff but not under Changes"))
        for path in sorted(claimed - changed):
            findings.append(Finding("claimed-not-in-diff", f"'{path}' is listed under Changes but is not in the diff"))

    if "Verification" in sections:
        findings.extend(check_verification(sections["Verification"]))

    if "Not done" in sections and not "\n".join(sections["Not done"]).strip():
        findings.append(Finding("not-done-empty", "Not done is empty: write what was not done, or 'Nothing.'"))
    return findings


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Check a task report against the files of its diff.")
    parser.add_argument("report", help="the report (pull request description), Markdown")
    parser.add_argument("changed_files", help="changed paths, one per line ('-' for standard input)")
    args = parser.parse_args(argv)
    if args.report == "-" and args.changed_files == "-":
        print("error: only one of the two inputs can be standard input", file=sys.stderr)
        return 2

    try:
        report = _read(args.report)
        changed = {line.strip() for line in _read(args.changed_files).splitlines() if line.strip()}
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    findings = check(report, changed)
    for finding in findings:
        print(finding)
    print(f"{len(changed)} changed file(s), {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
