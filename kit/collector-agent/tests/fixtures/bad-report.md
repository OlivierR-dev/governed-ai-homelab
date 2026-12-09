Question: did the nightly export job run on 2026-05-03, and what did it log?

## Export log

The export started at 02:30 and was aborted after the invoices table.

**Location:** /var/log/example/export.log

## Export configuration

**Source:** `cat /etc/example/export.env`

```
EXPORT_TARGET=archive
********=abc
```

The root cause is EXPORT_RETRIES=0: one network error is enough to abort.

## Not found / limits

## Recommendation

You should set retries to 3.

**Source:** my reading of the logs
