Question: did the nightly export job run on 2026-05-03, and what did it log?

## Scheduler entry for the export job

**Source:** `grep -n export /etc/example/schedule.conf`

```
14:30 2 * * * example-export --target archive
```

**Location:** /etc/example/schedule.conf, line 14

## Export log, night of 2026-05-03

**Source:** `grep -n '2026-05-03T02' /var/log/example/export.log`

```
812:2026-05-03T02:30:01+02:00 export started, 4 tables
813:2026-05-03T02:30:07+02:00 table orders: 18204 rows
814:2026-05-03T02:30:09+02:00 table invoices: connection reset by peer
815:2026-05-03T02:30:09+02:00 export aborted, exit 3
```

**Location:** /var/log/example/export.log, lines 812 to 815, 2026-05-03T02:30+02:00

## Export configuration

**Source:** `cat /etc/example/export.env`

```
EXPORT_TARGET=archive
EXPORT_TOKEN=********
EXPORT_RETRIES=0
```

**Location:** /etc/example/export.env, whole file (3 lines)

## Not found / limits

- `grep -n '2026-05-03' /var/log/example/archive.log` returned nothing. Raw
  sample of the same file, to show the date format matches:

```
2026-05-02T02:31:12+02:00 received export, 4 tables
```

- `journalctl -u example-export` failed: `No journal files were found.`
