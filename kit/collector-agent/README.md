# Collector agent: it collects, it never concludes

Reading large logs or sweeping fifty files is slow and expensive for the
agent that does the analysis. A small, cheap model can do the reading. The
risk is that it does a little analysis on the way: a summary instead of the
line, a "root cause" nobody asked for. The caller then builds on a
conclusion it never checked.

This pattern splits the roles and makes the split checkable:

| File | Role |
|---|---|
| [`collector.md`](collector.md) | Subagent definition (Claude Code format): read-only, raw excerpts with their command, a limits section, no conclusion |
| [`delegation.md`](delegation.md) | The other half, for the main agent: when to delegate, how to brief, and to re-check every excerpt before using it |
| [`check_collect_report.py`](check_collect_report.py) | Checks that a collector report follows the format |

Everything here is generic. The tool list is a minimal example; adapt it to
the read-only tools your environment has.

## Why the main agent re-checks

A collector that quotes faithfully is still a second-hand source. It may have
run the command on the wrong host, cut the excerpt one line too early, or
missed that an empty `grep` means the pattern was wrong. So the rule in
`delegation.md` is strict: a conclusion that rests on a reported excerpt is
checked again on the raw source before it is presented, and a point that was
not re-checked is left out, not flagged "unverified". The collector saves
reading time, not verification time.

## The limits section

`## Not found / limits` is mandatory and comes last. An empty search result
is the easiest thing to misread: "no error in the log" may only mean that the
filter missed. The collector has to give the exact pattern and a raw sample of
the source, so the caller can see the difference.

## The report checker

`check_collect_report.py` checks the format, not the truth of the excerpts:

- every item has a `**Source:**` command in backticks, a non-empty code
  block, and a `**Location:**`;
- the limits section is there, last, and not empty;
- prose outside code blocks does not use diagnosis phrases ("root cause",
  "this means", "I recommend"...). It is a phrase list, so a tripwire rather
  than a judge, and quoted logs are ignored;
- a masked secret keeps its key name (`API_TOKEN=********`, not
  `********=abc`), so the caller knows what was hidden.

```sh
python check_collect_report.py report.md      # or - for standard input
python -m unittest discover -s tests -v
```

Exit codes: `0` follows the format, `1` at least one finding, `2` usage error.

## The negative probe

[`tests/fixtures/bad-report.md`](tests/fixtures/bad-report.md) breaks every
rule at least once: a summary instead of an excerpt, a root cause, a
recommendation, a masked key, an empty limits section in the wrong place. CI
requires the checker to reject it with exit code 1, and the unit tests require
every documented rule to fire on it.
