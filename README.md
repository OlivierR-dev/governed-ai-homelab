# governed-ai-homelab

Notes, posts and articles on running AI agents in a homelab where mistakes are not free: governance, verifiable decision records, fail-closed checks, separated agent roles, review.

Work in progress. Reusable patterns are in `kit/`; posts and articles come next.

## Layout

| Path | Content |
|---|---|
| `posts/fr`, `posts/en` | LinkedIn posts (mostly French) |
| `articles/fr`, `articles/en` | Blog articles, also published as a site: [olivierr-dev.github.io/governed-ai-homelab](https://olivierr-dev.github.io/governed-ai-homelab/) |
| `kit/` | Reusable patterns, with fictional examples: [`adr-validator`](kit/adr-validator/), [`agents-md`](kit/agents-md/), [`label-gate`](kit/label-gate/), [`collector-agent`](kit/collector-agent/), [`review-protocol`](kit/review-protocol/) |
| `docs/style-guide.md` | Writing style guide (French) |
| `tools/lint_style.py` | Style linter run in CI on `posts/` and `articles/` |
| `_config.yml`, `index.md` | GitHub Pages site: articles only, built on every pull request (`.github/workflows/pages.yml`) |

## Checks

Every pull request runs the style linter, its unit tests, a negative probe that must be rejected (`tests/fixtures/tics.md`), and a Gitleaks scan of the full history. Each pattern in `kit/` that ships code has its own tests and negative probe (`.github/workflows/kit.yml`). The site build (`.github/workflows/pages.yml`) runs too, so an article that breaks the site cannot be merged. All of these checks are required: `main` only moves through pull requests that pass them (`.github/ruleset-main.json`).

```sh
python -m unittest discover -s tests
python tools/lint_style.py posts articles
```

## License

Code (`kit/`, `tools/`, `tests/`) is under the [MIT License](LICENSE). Posts, articles and docs are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): reuse them, credit the source.

Contributions: [CONTRIBUTING.md](CONTRIBUTING.md). Security problems: [SECURITY.md](SECURITY.md).

Written with AI assistance; commits say so.
