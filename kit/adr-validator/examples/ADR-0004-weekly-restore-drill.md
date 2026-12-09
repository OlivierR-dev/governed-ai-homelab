+++
id = "ADR-0004"
title = "A weekly drill restores the latest backup"
status = "accepted"
supersedes = ["ADR-0002"]
date = 2026-04-06
rationale = "recorded"

[[verification]]
command = "tail -n 1 /var/log/example/restore-drill.log"
read_only = true
expected = "the last drill restored the archive and compared checksums"
observed = "2026-04-12T04:10:31+02:00 restore OK, 1834 files, checksums match"
observed_at = 2026-04-13T09:00:00+02:00
+++

# A weekly drill restores the latest backup

## Context

ADR-0002 only checked that an archive existed. An archive can exist and still
be unusable.

## Decision

Once a week, a job restores the latest archive into a scratch location and
compares checksums against the source. A failed drill raises an alert.

## Rationale

The only proof that a backup works is a restore. Checking the file is a proxy,
and the proxy had already been wrong once.

## Consequences

The drill takes about twenty minutes of disk activity each week. The nightly
existence check is retired.
