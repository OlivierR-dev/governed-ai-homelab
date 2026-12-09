# ADR validator: a decision record has to prove it is still true

Architecture decision records tend to rot. A record says "accepted", the
system changed months ago, and nobody can tell which records still describe
what runs. When AI agents read those records as context, a stale record is
worse than none: the agent repeats it with confidence.

This validator makes the status of a record something it has to earn. It is
a small, standalone Python script (standard library only, Python 3.11+) with
fictional example records and a negative probe. Everything here is made up
for the example; no record describes a real system.

## The format

One file per decision, named `ADR-NNNN-short-slug.md`. It starts with a TOML
front matter block between `+++` lines, then a free Markdown body.

```toml
+++
id = "ADR-0004"
title = "A weekly drill restores the latest backup"
status = "accepted"            # proposed | accepted | superseded | rejected
supersedes = ["ADR-0002"]      # optional
date = 2026-04-06              # decision date, a plain TOML date
rationale = "recorded"         # recorded | lost

[[verification]]               # one or more
command = "tail -n 1 /var/log/example/restore-drill.log"
read_only = true
expected = "the last drill restored the archive"   # optional
observed = "2026-04-12T04:10:31+02:00 restore OK"
observed_at = 2026-04-13T09:00:00+02:00
+++
```

See [`examples/`](examples/) for five records covering each case.

## The rules

1. **No proof, no acceptance.** An `accepted` record needs at least one
   `[[verification]]`: the command that was run, what it printed, and when.
   Without one, the record stays `proposed`, however obvious it looks.
2. **Proof must be read-only and dated.** `read_only = false` is rejected: a
   check that changes the system proves nothing about the system as it was.
   `observed_at` needs a timezone offset, cannot be in the future, and cannot
   predate the decision.
3. **A lost rationale is declared, not rebuilt.** When nobody knows why a
   decision was made, the record says `rationale = "lost"` and has no
   `## Rationale` section. A rationale written after the fact reads exactly
   like a real one, so the validator refuses it. With `rationale = "recorded"`,
   the section is required and cannot be empty.
4. **Supersession is checked both ways.** A `superseded` record names its
   successor, the successor exists and lists it in `supersedes`, and the other
   way round.
5. **Unknown keys are errors.** A typo such as `statut = "accepted"` would
   otherwise switch off every status rule without anyone noticing.

What it does not do: it does not run the commands, and `read_only` is a
declaration that a human reviews, not something the script can prove. It
checks that the evidence is there, well formed and consistent. Re-running the
commands and comparing their output is a separate job, and a natural next one.

## The negative probe

[`tests/fixtures/broken/`](tests/fixtures/broken/) is a corpus with one planted
defect per file. CI runs the validator on it and **fails unless the validator
rejects it** with exit code 1. A validator that silently stops detecting
anything, or crashes, cannot pass. The unit tests also check that every
planted defect is found, not just one of them.

The same idea applies to any automated check: before trusting that it passes,
make sure it can fail.

## Usage

```sh
python validate_adr.py path/to/adr/            # directories: every ADR-*.md below
python validate_adr.py ADR-0001-something.md   # or explicit files
python -m unittest discover -s tests -v
```

Exit codes: `0` valid, `1` at least one finding, `2` usage error. An empty
corpus is a usage error: a run that checked nothing is not a success.
