+++
id = "ADR-0003"
title = "Agent jobs stop after 30 minutes"
status = "accepted"
date = 2026-01-15
rationale = "lost"

[[verification]]
command = "grep -n 'timeout-minutes' .github/workflows/agent.yml"
read_only = true
expected = "a 30 minute timeout on the agent job"
observed = "18:    timeout-minutes: 30"
observed_at = 2026-03-20T14:02:00+01:00
+++

# Agent jobs stop after 30 minutes

## Context

The limit was set when the agent workflow was first written. This record was
created afterwards, while documenting existing decisions.

## Decision

The agent job is cancelled after 30 minutes.

## Consequences

The value is in force and verified above. Why 30 and not 20 or 60 is not
known: the reason was never written down, so `rationale = "lost"` says so.
Before changing the value, measure how long real jobs take, and record that
measurement as the rationale of a new decision.
