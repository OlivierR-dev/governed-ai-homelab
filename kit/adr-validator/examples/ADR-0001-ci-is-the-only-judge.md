+++
id = "ADR-0001"
title = "CI is the only judge of whether tests pass"
status = "accepted"
date = 2026-03-02
rationale = "recorded"

[[verification]]
command = "grep -n 'needs:' .github/workflows/deploy.yml"
read_only = true
expected = "the deploy job waits for the test and secret-scan jobs"
observed = "12:    needs: [tests, secret-scan]"
observed_at = 2026-03-04T09:15:00+01:00
+++

# CI is the only judge of whether tests pass

## Context

A coding agent reports "all tests pass" at the end of each task. Over one
month, that report was wrong several times: tests skipped, tests run against
a stale build, or no test run at all.

## Decision

The agent's own report carries no weight. A change is deployable only when the
CI run on the pushed commit is green, and the deploy job depends on it.

## Rationale

The party that writes the code does not get to validate it. CI runs in a
clean environment the agent does not control, so its verdict cannot be
talked into passing.

## Consequences

Every task ends with a CI run, which costs minutes. A red run blocks the
deploy even when the agent insists the failure is unrelated.
