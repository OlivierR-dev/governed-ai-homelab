# AGENTS.md template, issue template and report checker

Three files for a repository where coding agents pick up issues and open pull
requests, with a human who reviews and merges:

| File | Role |
|---|---|
| [`AGENTS.md`](AGENTS.md) | What an agent may take, what it may do, what it must not touch, when it stops, how it reports |
| [`ISSUE_TEMPLATE.md`](ISSUE_TEMPLATE.md) | The issue as a contract: a goal, a scope, and **Done when** criteria a command can check |
| [`check_report.py`](check_report.py) | Checks the pull request description against the diff, in CI |

Everything here is generic and fictional: labels, paths and issue numbers are
examples to adapt.

## Why the issue template matters most

Once an agent writes the code, the pace of work depends on how fast someone
can write an issue the agent cannot misread. A **Done when** criterion such as
"`python -m unittest tests.test_parser` passes, including a new test for an
empty file" can be checked by anyone, including CI. "The parser is more robust"
cannot, and the agent will fill the gap with a guess.

## What AGENTS.md does not do

It is guidance, not a control. An agent can misread it, and a prompt can be
argued with. Anything that must hold belongs somewhere an agent cannot talk
its way past:

- eligibility (the `agent-ok` label) in the `if` condition of the workflow
  that starts the agent;
- "never push to `main`" in branch protection;
- "CI is the judge" in required status checks;
- "the report matches the diff" in `check_report.py`, run as a check.

The file says so in its own first section, so that an agent reading it does
not mistake it for the safety net.

## The report checker

Agents tend to describe the change they meant to make. The checker compares
what the report says with what the diff contains:

- every file in the diff is listed under **Changes**, and nothing else is;
- **Verification** has at least one `$ command` line, each followed by its
  output;
- **Not done** is filled in, if only with "Nothing.";
- an empty diff is a finding: an empty pull request is not an answer.

It does not judge whether the change is right; review and CI do that. It
catches the report that does not match the work.

```sh
git diff --name-only origin/main...HEAD | python check_report.py report.md -
python -m unittest discover -s tests -v
```

Exit codes: `0` consistent, `1` at least one finding, `2` usage error.

In a pull request workflow, the description comes from the GitHub CLI (a
sketch: this repository does not run it on its own pull requests):

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    fetch-depth: 0
- env:
    GH_TOKEN: ${{ github.token }}
    PR: ${{ github.event.pull_request.number }}
    BASE: ${{ github.event.pull_request.base.ref }}
  run: |
    gh pr view "$PR" --json body --jq .body > report.md
    git diff --name-only "origin/$BASE...HEAD" | python check_report.py report.md -
```

The description is read at run time, so trigger the workflow on `edited` as
well as `opened` and `synchronize`: a corrected report then re-runs the check.

## The negative probe

[`tests/fixtures/bad-report.md`](tests/fixtures/bad-report.md) is a report
with five planted defects, among them a file claimed but never committed and
"All tests pass, verified locally" with no command. CI requires the checker to
reject it with exit code 1, and the unit tests require all five findings. A
test also checks that the sample report shown in `AGENTS.md` passes, so the
documentation and the checker cannot drift apart.
