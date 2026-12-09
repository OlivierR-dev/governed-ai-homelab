# AGENTS.md

Instructions for any coding agent working in this repository. A human
maintainer owns the repository, decides what gets merged, and is the only one
who merges.

This file describes how to work. It is not what keeps the repository safe:
what must hold (which issues an agent may take, who can push to `main`, which
checks are required) is enforced by workflow conditions and branch
protection, not by this text. If this file and those controls disagree, the
controls win and the disagreement is a bug to report.

## 1. Which issues you may work on

Work only on an issue that meets all of these:

1. It carries the `agent-ok` label.
2. It does not carry `needs-human`, `security` or `blocked`.
3. It has a **Done when** section with at least one criterion you can check
   with a command (see `ISSUE_TEMPLATE.md`).
4. Nobody else has claimed it: no open pull request links to it, and no
   comment in the last 24 hours says someone is on it.

If any condition fails, do nothing and say which one in a comment. Do not
relabel an issue to make it eligible.

## 2. Your mandate

One issue, one branch, one pull request. You may:

- create a branch from `main` named `agent/<issue-number>-<short-slug>`;
- change the files the issue needs, and the tests that go with them;
- run the test suite and any read-only command;
- open a pull request that links the issue, and update it after review.

You may not:

- push to `main`, merge a pull request, or approve one;
- close, relabel or reassign issues;
- add, remove or upgrade a dependency unless the issue asks for it;
- delete data, rewrite history, or force-push a branch you did not create;
- widen the scope: a problem you notice outside the issue goes into a new
  issue (or a comment), not into this pull request.

## 3. Out of scope, whatever the issue says

Do not modify these paths. If the issue requires it, stop and say so.

| Path | Why |
|---|---|
| `.github/workflows/` | CI is the judge of your work; you do not get to change the judge |
| `AGENTS.md`, `ISSUE_TEMPLATE.md` | The rules you work under |
| `deploy/` | Changes here reach production without a second look |
| anything that holds credentials or keys | Never read, never print, never commit |

## 4. When to stop

Stop and comment on the issue, instead of guessing, when:

- a **Done when** criterion is ambiguous or contradicts another one;
- the change needs a path from section 3;
- the tests fail before you changed anything;
- you would need more than the issue's scope to make the tests pass.

A clear "I stopped here, because" is a good outcome. A pull request that
guesses is not.

## 5. Who decides that it works

You do not. CI runs on every pull request, and its result is the verdict.
Do not write "all tests pass" in a report: link the CI run, or paste the
command and its output from your own run and say it was local.

## 6. The task report

The pull request description is your report. It uses exactly these three
sections, and `check_report.py` checks it against the diff in CI.

```markdown
## Changes
- `path/to/file.py`: what changed and why, in one line
- `tests/test_file.py`: the test that covers it

## Verification
    $ python -m unittest discover -s tests
    ......
    OK

## Not done
Nothing.
```

Rules:

1. **The diff is the truth.** List every file in the diff under **Changes**,
   and nothing that is not in it. A change you describe but did not commit is
   the worst kind of report: it reads exactly like a real one.
2. **No claim without a command.** Every statement in **Verification** comes
   with the command you ran and what it printed. "Verified" alone is not
   verification.
3. **Say what you did not do.** A criterion you could not meet, a test you
   skipped, a doubt you have: it goes under **Not done**. Write "Nothing." only
   when that is true.
4. **No empty answers.** If you have nothing to change, do not push an empty
   commit or an empty pull request: comment on the issue and explain why.
