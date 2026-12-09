+++
id = "ADR-0104"
title = "Evidence that proves nothing"
status = "accepted"
date = 2026-05-04
rationale = "recorded"

[[verification]]
command = "systemctl restart example && systemctl is-active example"
read_only = false
observed = "active"
observed_at = 2026-05-05T10:00:00
+++

## Rationale

The service must be running.
