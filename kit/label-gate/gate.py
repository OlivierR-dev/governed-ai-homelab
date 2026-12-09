#!/usr/bin/env python3
"""Decide whether an agent may start on an issue. The prompt never decides.

Input: one JSON file assembled by the workflow (see agent-on-label.yml):
  {
    "event": <the issues/labeled event payload>,
    "issue": <the issue as the API returns it at run time>,
    "sender_permission": "<permission of the user who added the label>"
  }

The issue is read again from the API when the job runs, not taken from the
event payload: labels added in the meantime (the lock, a blocking label)
must count.

Refusal reasons (exit code 1):
  wrong-event          not an issues/labeled event
  wrong-label          the label added is not the trigger label
  issue-mismatch       the event and the fetched issue are not the same issue
  bot-sender           the label was added by a bot: an agent cannot make work eligible
  sender-permission    the label was added by someone below maintain permission
  pull-request         the "issue" is a pull request
  not-open             the issue is closed
  trigger-removed      the trigger label is no longer on the issue
  blocking-label       the issue carries a blocking label
  locked               the lock label is present: another run holds the issue
  no-done-when         no "## Done when" section with a filled checklist item

Exit codes: 0 eligible, 1 refused, 2 malformed input. The workflow starts the
agent only on an explicit "eligible", so a crash or a missing output refuses.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from typing import List, Optional

TRIGGER_LABEL = "agent-ok"
LOCK_LABEL = "agent-working"
BLOCKING_LABELS = ("needs-human", "security", "blocked")
ALLOWED_PERMISSIONS = ("admin", "maintain")

DONE_WHEN_RE = re.compile(r"^##[ \t]+Done when[ \t]*$", re.MULTILINE | re.IGNORECASE)
NEXT_HEADING_RE = re.compile(r"^#{1,2}[ \t]", re.MULTILINE)
FILLED_ITEM_RE = re.compile(r"^\s*[-*][ \t]+\[[ xX]\][ \t]+\S", re.MULTILINE)


class BadInput(ValueError):
    pass


@dataclass(frozen=True)
class Refusal:
    rule: str
    message: str

    def __str__(self) -> str:
        return f"[{self.rule}] {self.message}"


def _label_names(issue: dict) -> List[str]:
    labels = issue.get("labels")
    if not isinstance(labels, list):
        raise BadInput("issue.labels must be a list")
    names = []
    for label in labels:
        name = label.get("name") if isinstance(label, dict) else label
        if not isinstance(name, str):
            raise BadInput("every label needs a name")
        names.append(name)
    return names


def has_done_when(body: Optional[str]) -> bool:
    """True when the body has a Done when section with at least one filled checklist item."""
    if not body:
        return False
    body = body.replace("\r\n", "\n")
    match = DONE_WHEN_RE.search(body)
    if not match:
        return False
    rest = body[match.end():]
    end = NEXT_HEADING_RE.search(rest)
    section = re.sub(r"<!--.*?-->", "", rest[:end.start()] if end else rest, flags=re.DOTALL)
    return bool(FILLED_ITEM_RE.search(section))


def decide(data: dict) -> List[Refusal]:
    """Every reason to refuse. An empty list means eligible."""
    if not isinstance(data, dict):
        raise BadInput("the input must be a JSON object")
    event, issue = data.get("event"), data.get("issue")
    permission = data.get("sender_permission")
    if not isinstance(event, dict) or not isinstance(issue, dict) or not isinstance(permission, str):
        raise BadInput("the input needs 'event' and 'issue' objects and a 'sender_permission' string")

    refusals = []
    label = event.get("label") if isinstance(event.get("label"), dict) else {}
    sender = event.get("sender") if isinstance(event.get("sender"), dict) else {}
    event_issue = event.get("issue") if isinstance(event.get("issue"), dict) else {}

    if event.get("action") != "labeled" or not event_issue:
        refusals.append(Refusal("wrong-event", "only an issues/labeled event can start the agent"))
    if label.get("name") != TRIGGER_LABEL:
        refusals.append(Refusal("wrong-label", f"the label added is not '{TRIGGER_LABEL}'"))
    if event_issue and event_issue.get("number") != issue.get("number"):
        refusals.append(Refusal("issue-mismatch", "the fetched issue is not the one in the event"))
    if sender.get("type") != "User":
        refusals.append(Refusal("bot-sender", "the label must be added by a person, not a bot or an app"))
    if permission not in ALLOWED_PERMISSIONS:
        refusals.append(Refusal("sender-permission",
                                f"'{permission}' permission cannot start the agent (needs {' or '.join(ALLOWED_PERMISSIONS)})"))

    if issue.get("pull_request") is not None:
        refusals.append(Refusal("pull-request", "pull requests are not eligible"))
    if issue.get("state") != "open":
        refusals.append(Refusal("not-open", "the issue is not open"))

    names = _label_names(issue)
    if TRIGGER_LABEL not in names:
        refusals.append(Refusal("trigger-removed", f"'{TRIGGER_LABEL}' is no longer on the issue"))
    for name in BLOCKING_LABELS:
        if name in names:
            refusals.append(Refusal("blocking-label", f"the issue carries '{name}'"))
    if LOCK_LABEL in names:
        refusals.append(Refusal("locked", f"'{LOCK_LABEL}' is present: another run holds this issue"))

    body = issue.get("body")
    if body is not None and not isinstance(body, str):
        raise BadInput("issue.body must be a string or null")
    if not has_done_when(body):
        refusals.append(Refusal("no-done-when", "the issue has no '## Done when' section with a filled checklist item"))
    return refusals


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Decide whether an agent may start on an issue.")
    parser.add_argument("input", help="JSON file with 'event', 'issue' and 'sender_permission'")
    args = parser.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as handle:
            refusals = decide(json.load(handle))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, BadInput) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    for refusal in refusals:
        print(refusal)
    print("eligible" if not refusals else f"refused ({len(refusals)} reason(s))")
    return 1 if refusals else 0


if __name__ == "__main__":
    sys.exit(main())
