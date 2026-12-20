# Contributing

This is a personal repository, but issues and pull requests are welcome: a mistake in a post, a checker that accepts something it should reject, a pattern that does not hold up.

- Everything reaches `main` through a pull request, and every required check must pass. `main` cannot be pushed to directly.
- Posts and articles follow [`docs/style-guide.md`](docs/style-guide.md). The linter enforces its section 4: rewrite the text, do not weaken a rule.
- A change to a checker in `kit/` comes with its tests, and its negative probe must still be rejected.
- No infrastructure details: addresses, host names, domain names, network layout, exact software versions, internal identifiers. The examples in `kit/` are fictional and stay that way.
- Code, comments and READMEs are in English. Posts and articles go in their language folder.

Run the checks locally:

```sh
python -m unittest discover -s tests
python tools/lint_style.py posts articles
```

Each pattern in `kit/` documents its own commands in its README.
