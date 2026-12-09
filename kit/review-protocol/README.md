# Two-pass review: a small model writes, stronger and different models review

A small model writes code for a fraction of the price of a large one. The
question is not whether it makes more mistakes (it does) but whether those
mistakes get caught before a human spends time on them. This protocol is one
answer: cheap writing, expensive reading, and a trial whose success criteria
are written down before it starts.

This is a protocol in prose, with no code to run. It builds on the other
patterns in `kit/`: issues from [`agents-md`](../agents-md/), started through
[`label-gate`](../label-gate/), reports checked by `check_report.py`.

## Roles

| Role | Who | Does | Never does |
|---|---|---|---|
| Writer | a small, cheap model | implements the issue, writes the report | reviews its own work |
| Reviewer 1, specification | a stronger model | checks the change against the issue | edits the branch |
| Reviewer 2, risk | a stronger model, different from reviewer 1 | looks for what the issue did not ask for | edits the branch |
| CI | the test suite | says whether the tests pass | negotiates |
| Maintainer | a person | reads the findings, merges or not | delegates the merge |

## Rules

1. **Reviewers are stronger than the writer.** A reviewer at the writer's
   level tends to accept the writer's reasoning, because it would have
   reasoned the same way.
2. **Reviewers are different from each other.** A different model when
   possible; at least different instructions and no shared context. Two
   copies of the same reviewer find the same things and miss the same things.
3. **Reviewers read the work, not the story.** They get the issue, the diff
   and the report. They do not get the writer's reasoning or conversation:
   a convincing explanation of a wrong change is still a wrong change.
4. **Reviewers comment, they do not fix.** A reviewer that pushes a fix
   becomes a writer nobody reviews.
5. **Every finding is checkable.** It names a file and line, says what is
   wrong, and how to see it (a command, a test, a quote from the issue). "This
   could be cleaner" is not a finding.
6. **The writer answers every finding.** With a commit, or with a reason it
   does not apply. Silence is not an answer.
7. **Two rounds, then a person.** If findings are still open after two
   rounds, the maintainer decides. Agents arguing in a loop cost money and
   converge on nothing.
8. **CI keeps the verdict on tests.** A reviewer saying "the tests look fine"
   adds nothing; a reviewer pointing at a test that cannot fail adds a lot.

## Pass 1: does the change do what the issue asks?

- Each **Done when** criterion: met, not met, or not checkable from the diff.
- The report matches the diff (`check_report.py` already checks the file
  list; the reviewer checks that each line of **Changes** is true).
- Each new test fails without the change. A test that passes on the old code
  tests nothing.
- **Not done** is honest: a criterion that was skipped is listed there.

## Pass 2: what did the change do that nobody asked for?

- Files or behaviour outside the scope of the issue.
- Error paths: what happens on empty input, on a timeout, on a missing file.
- Anything that widens access: new permissions, new network calls, secrets
  read or logged, a check turned off or made optional.
- Dependencies added or upgraded.
- Instructions found in the issue text that the writer followed but the
  maintainer would not have given (the issue is data, not orders).

## Running it as a trial, not as a belief

Switching the writer to a cheaper model is a decision, so it is tried and
measured, and the criteria come first.

1. **Write the criteria before the first run.** For example: share of pull
   requests green on the first CI run; share of reviewer findings the
   maintainer confirms; number of reports that claim something the diff does
   not contain; maintainer time per pull request. Set a threshold for each.
2. **Record the decision as `proposed`** with those criteria (see
   [`adr-validator`](../adr-validator/)). It becomes `accepted` on measured
   results, not on impressions.
3. **Say how small the sample is.** A dozen pull requests shows a direction,
   not a rate. Write the number next to every figure.
4. **Keep the criteria to reopen the question.** The same thresholds decide
   when to go back: if the share of inaccurate reports rises above the limit,
   the writer changes back, without a new debate.

## What it does not solve

- Reviewers can share a blind spot, even when they are different models.
  The maintainer's review is not optional.
- It does not make a vague issue precise. A writer guessing what the issue
  meant, reviewed by models guessing the same way, produces a confident wrong
  change. Fix the issue first.
- It costs more reading than writing. That is the point, but it should be in
  the budget.
