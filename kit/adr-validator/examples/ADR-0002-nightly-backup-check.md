+++
id = "ADR-0002"
title = "A nightly job checks that the backup archive exists"
status = "superseded"
superseded_by = "ADR-0004"
date = 2026-03-10
rationale = "recorded"

[[verification]]
command = "crontab -l"
read_only = true
observed = "30 3 * * * /opt/example/check-backup.sh"
observed_at = 2026-03-11T08:00:00+01:00
+++

# A nightly job checks that the backup archive exists

## Context

Backups ran every night, but nothing told us when one was missing.

## Decision

A nightly job checks that the latest archive exists and is not empty, and
raises an alert otherwise.

## Rationale

It was the cheapest check that would have caught the one failure we had seen.

## Consequences

An archive that exists but cannot be restored still passes. ADR-0004 closes
that gap.
