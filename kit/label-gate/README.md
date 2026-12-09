# Label gate: what must be guaranteed does not go in a prompt

An agent's instructions can say "only work on issues labelled `agent-ok`".
The agent may follow them, or misread them, or be talked out of them by the
text of the issue it reads. Eligibility is a guarantee, so it is decided
before the agent starts, by code the agent does not run and cannot change.

| File | Role |
|---|---|
| [`agent-on-label.yml`](agent-on-label.yml) | Example workflow: starts the agent only through the gate |
| [`gate.py`](gate.py) | The decision: eligible or refused, with every reason |

Everything here is a generic template: labels, names and the agent step are
placeholders. The workflow lives in `kit/`, so it never runs in this
repository.

## Two barriers

1. **The job condition.** Before a runner starts, the `if` of the `gate` job
   keeps only the trigger label, on an open issue that is not a pull request,
   added by a person. Most events stop here, at no cost.
2. **`gate.py`, on fresh data.** The event payload is a snapshot of the
   moment the label was added. The gate reads the issue again from the API,
   so a lock or a blocking label added in the meantime counts. It also checks
   that the person who added the label has maintain or admin permission, and
   that the issue has a filled **Done when** checklist.

The agent job runs only when the gate says `eligible=true`. A refusal, a
crash, a timeout or an empty output all leave it skipped.

## One run per issue

The concurrency group is per issue, without cancellation, so two label events
on the same issue run one after the other. The first one takes the lock
(`agent-working`); the second reads the issue again, sees the lock, and is
refused. Releasing the lock (when the pull request is merged or closed) is
left to the adopter.

## Limits worth knowing

- **The bot check is only as good as the agent's identity.** The gate refuses
  a label added by a bot or an app. If the agent runs with a person's token,
  GitHub sees that person, and no workflow can tell them apart. Give the agent
  its own identity, and do not give it maintain permission.
- **The gate decides who may start, not what the agent does.** The agent job
  gets only the permissions it needs, and branch protection keeps the merge
  with a human. Those are the other half of the guarantee.

## Tests and negative probe

[`tests/fixtures/refused/`](tests/fixtures/refused/) holds one input per
refusal reason, each built from the eligible example by a single change. CI
requires the gate to refuse every one of them with exit code 1, and the
eligible example to pass. The unit tests check that each fixture is refused
for its own reason only, that every documented reason has a fixture, and that
the example workflow keeps its guards (explicit `eligible`, job condition,
concurrency group, no default permissions).

```sh
python gate.py examples/eligible.json          # exit 0: eligible
python gate.py tests/fixtures/refused/locked.json   # exit 1: refused
python -m unittest discover -s tests -v
```
