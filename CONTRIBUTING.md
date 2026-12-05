# Contributing

**Questions first?** [Open an issue](https://github.com/pesto-c/retrieval-permissions-checker/issues/new) or reach me through my GitHub profile, [@pesto-c](https://github.com/pesto-c). Happy to help.

Thanks for helping. The most useful contributions are new pipeline designs to test, adapters for other frameworks, permission importers (Microsoft Graph, Google Drive, Okta, OpenFGA, SpiceDB), and results on new public datasets.

## Setup

```bash
uv sync --all-extras
```

```bash
uv run pytest -q
```

```bash
uv run ruff check .
```

Tests that need downloaded data or a model skip when it's missing. [DATA.md](DATA.md) explains how to get it.

## Rules

- **Write the test first.** Each new design, permission rule or metric needs a test that fails without it.
- **Keep data out of the repository.** Datasets, models and generated rows live outside the project. Results and docs contain only counts and rates: no names, IDs, emails or document text.
- **Make results reproducible.** Pin every new data source in DATA.md with its version, checksum and license, and give the commands that regenerate the numbers. Run the same seed twice and check the reports match.
- **Report what was measured.** Say what is real and what is assumed or modeled, and keep claims to what the results show.

## Pull requests

Keep each pull request to one change. Describe what it changes, how you tested it, and, for new results, the exact commands and seeds.
