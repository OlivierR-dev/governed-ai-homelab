#!/usr/bin/env python3
"""Check a collector report against the format of collector.md.

A report is Markdown: one "## " section per item, then a final
"## Not found / limits" section.

Rules (each finding makes the exit code 1):
  no-limits            no "## Not found / limits" section, or it is empty
  limits-not-last      the limits section is not the last one
  no-source            an item has no "**Source:**" line with a command in backticks
  no-excerpt           an item has no non-empty code block
  no-location          an item has no "**Location:**" line
  conclusion           text outside code blocks reads like a diagnosis or a fix
  masked-key           a secret was masked over its key name, not only its value

The conclusion rule is a phrase list, so it is a tripwire, not a judge: it
catches the usual ways a collector slips into analysis. Code blocks are
ignored, since quoted logs may say anything.

Exit codes: 0 report follows the format, 1 at least one finding,
2 usage error (unreadable file). Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple

LIMITS = "Not found / limits"

HEADING_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
SOURCE_RE = re.compile(r"^\*\*Source:\*\*[ \t]*`[^`]+`")
LOCATION_RE = re.compile(r"^\*\*Location:\*\*[ \t]*\S")

CONCLUSION_PHRASES = (
    "root cause", "the cause is", "is caused by", "the problem is", "the issue is",
    "this means", "this shows that", "this proves", "which explains",
    "i recommend", "we should", "you should", "to fix", "the fix is", "should be fixed",
    "most likely", "probably because",
)
CONCLUSION_RE = re.compile(r"\b(" + "|".join(re.escape(p) for p in CONCLUSION_PHRASES) + r")\b", re.IGNORECASE)

# A masked key looks like "****=value" or "[REDACTED]: value": the mask stands where the name should be.
MASKED_KEY_RE = re.compile(r"(^|[\s{,\"'])(\*{3,}|\[REDACTED\]|<redacted>|x{4,})[\"']?\s*[=:]\s*\S", re.IGNORECASE)


@dataclass(frozen=True)
class Finding:
    section: str
    rule: str
    message: str

    def __str__(self) -> str:
        return f"[{self.rule}] {self.section}: {self.message}"


@dataclass
class Section:
    title: str
    prose: List[str]
    code: List[List[str]]


def split(report: str) -> List[Section]:
    """Sections with their prose lines and code blocks. Headings inside code are text."""
    sections: List[Section] = []
    block: Optional[List[str]] = None
    for line in report.replace("\r\n", "\n").split("\n"):
        if FENCE_RE.match(line):
            if block is None:
                block = []
            else:
                if sections:
                    sections[-1].code.append(block)
                block = None
            continue
        if block is not None:
            block.append(line)
            continue
        heading = HEADING_RE.match(line)
        if heading:
            sections.append(Section(heading.group(1), [], []))
        elif sections:
            sections[-1].prose.append(line)
    if block is not None and sections:
        sections[-1].code.append(block)  # an unclosed block still counts as quoted text
    return sections


def _conclusions(section: Section) -> List[Finding]:
    findings = []
    for line in section.prose:
        if SOURCE_RE.match(line) or LOCATION_RE.match(line):
            continue
        match = CONCLUSION_RE.search(line)
        if match:
            findings.append(Finding(section.title, "conclusion",
                                    f"'{match.group(1)}': report what was seen, leave the diagnosis to the caller"))
    return findings


def check(report: str) -> List[Finding]:
    sections = split(report)
    findings = []
    titles = [s.title for s in sections]

    if LIMITS not in titles:
        findings.append(Finding("report", "no-limits", f"no '## {LIMITS}' section"))
    else:
        limits = sections[titles.index(LIMITS)]
        if titles[-1] != LIMITS:
            findings.append(Finding(LIMITS, "limits-not-last", "the limits section must come last"))
        if not "\n".join(limits.prose).strip() and not limits.code:
            findings.append(Finding(LIMITS, "no-limits", "the limits section is empty: say what was not found, or 'None.'"))

    for section in sections:
        if section.title != LIMITS:
            if not any(SOURCE_RE.match(line) for line in section.prose):
                findings.append(Finding(section.title, "no-source", "no '**Source:**' line with the exact command in backticks"))
            if not any("".join(block).strip() for block in section.code):
                findings.append(Finding(section.title, "no-excerpt", "no raw excerpt in a code block"))
            if not any(LOCATION_RE.match(line) for line in section.prose):
                findings.append(Finding(section.title, "no-location", "no '**Location:**' line"))
        findings.extend(_conclusions(section))
        for block in section.code:
            for line in block:
                if MASKED_KEY_RE.search(line):
                    findings.append(Finding(section.title, "masked-key",
                                            "mask only the value after the first '=' or ':', keep the key name"))
                    break
    return findings


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Check a collector report against collector.md.")
    parser.add_argument("report", help="the report, Markdown ('-' for standard input)")
    args = parser.parse_args(argv)
    try:
        if args.report == "-":
            text = sys.stdin.read()
        else:
            with open(args.report, encoding="utf-8") as handle:
                text = handle.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    findings = check(text)
    for finding in findings:
        print(finding)
    print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
