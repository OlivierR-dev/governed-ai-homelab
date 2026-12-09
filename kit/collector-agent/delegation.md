# Delegating collection to the `collector` agent

Instructions for the main agent, the one that analyses and decides. Paste
this section into its instructions file.

## When to delegate

- **Delegate** bulky collection: large logs, sweeping many files, reading
  documentation, inventories of states or settings.
- **Do not delegate** a targeted read of one or two files or commands: doing
  it yourself costs less than briefing an agent that starts from nothing.

## How to brief

The collector sees neither this conversation nor your notes. Give it the
precise question, the hosts, paths and time ranges, and the known traps that
matter (a log that rotates at midnight, a filter that is case sensitive).

## What to do with its report

- **Analysis and fixes stay with you.** Any conclusion that rests on an
  excerpt reported by the collector is checked again on the raw source
  (command re-run, file re-read) before it reaches the user.
- **An unchecked point does not appear in your answer**, not even marked
  "unverified": check it again, or leave it out.
- **A partial report is not a result.** If the collector hit its turn limit,
  resume it rather than concluding on an incomplete collection.
