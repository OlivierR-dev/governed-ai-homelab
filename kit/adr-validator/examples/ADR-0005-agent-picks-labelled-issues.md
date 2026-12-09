+++
id = "ADR-0005"
title = "The agent only works on issues carrying an eligibility label"
status = "proposed"
date = 2026-04-20
rationale = "recorded"
+++

# The agent only works on issues carrying an eligibility label

## Context

The agent can be started on any open issue. Some issues are vague, others
touch areas where a mistake is expensive.

## Decision

The workflow that starts the agent filters on a label in its `if` condition.
An issue without the label is ignored, whatever its text says.

## Rationale

Eligibility is a guarantee, so it belongs in the workflow, not in the prompt.
A prompt can be argued with; an `if` condition cannot.

## Consequences

Someone has to label issues. The record stays proposed until a run on a
labelled issue, and a skipped run on an unlabelled one, have been observed.
