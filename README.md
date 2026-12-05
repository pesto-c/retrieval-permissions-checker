# RetrievalPermissionsChecker

[![CI](https://github.com/pesto-c/retrieval-permissions-checker/actions/workflows/ci.yml/badge.svg)](https://github.com/pesto-c/retrieval-permissions-checker/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

**Test whether your RAG pipeline hands the model documents a user isn't allowed to see.**

RetrievalPermissionsChecker (`rpcheck`) records which documents reach the model for each user and checks each one against who may read it. It works inside LlamaIndex and Haystack without changing your pipeline. Its sweep runs your own documents through 14 common pipeline designs and recommends the safest one that still finds what people ask about. It handles real-world permissions: deny rules, nested groups, everyone/guests, and names it can't resolve, which grant nobody.

## What it found on public data

Public legal, security and customer-support data, 10 seeds, bge search models ([method and full results](docs/robustness.md)):

| Pipeline design | Questions that leaked | Found what was asked |
|---|---|---|
| One document per permission unit, filtered inside the search | **0%** in all 200 runs | 89–100% |
| Filtered after the search, 5× over-fetch | 0% | within 3 points of the above |
| Merged chunks (thread, folder, court), readable by anyone in the unit | 61–97% | 51–98% |
| Merged chunks, readable only by people on every item | 0% | 21–35% |
| Cache keyed on the question only | 4–18% | 84–96% |
| Filter ignores deny rules (ethical walls) | walled-off people got the walled document on **92–100%** of their questions | 89–100% |

Dropping deny rules is invisible to a tester that flattens permissions without them: it scores that pipeline 0%. In the security data, all 5 people really removed from a Mozilla security bug could still retrieve it from a stale index, and checking permissions at query time fixed every one ([field results](docs/fields.md)). This maps to OWASP's Top 10 for LLM Applications 2025: LLM02 Sensitive Information Disclosure and LLM08 Vector and Embedding Weaknesses.

A clean result is evidence for the questions asked, not proof that a pipeline is secure.

> **Questions, ideas, or want to try this on your own pipeline?** Reach out: [open an issue](https://github.com/pesto-c/retrieval-permissions-checker/issues/new) or contact me through my GitHub profile, [@pesto-c](https://github.com/pesto-c). I'm happy to help.

## Try it on your own documents

```bash
pip install retrieval-permissions-checker
```

```bash
rpcheck sweep my_docs.jsonl --groups groups.json --out report.md
```

One row per permission unit: `{"id": "...", "text": "...", "readers": ["ana", "finance"], "container": "thread-or-page"}` (CSV works too, readers separated by `;`). Add `--groups groups.json` to expand group names into members and `--questions q.jsonl` to use your own questions; otherwise questions are generated. The sweep runs your data through up to 14 common designs (per record or per thread, filter inside or after search, whole-thread expansion, caches, revoked access with and without a re-sync, and shortcuts that ignore deny entries or nested groups) and recommends the leak-free design that most often finds the topic asked about. `--check "<setup>"` exits 1 if that design leaks, for CI. Settings can live in a TOML file passed with `--config`.

Real permissions are messy, and the input can say so:

| Field or name | Meaning |
|---|---|
| `deny` on a row | People or groups removed from the grant. Deny wins, as in Microsoft Graph connector ACLs. |
| a group inside a group | Resolved to any depth (cycles are safe). |
| `everyone`, `everyone_except_guests` | Everyone in the directory; the second leaves out `$guests`. |
| `"$people"` in groups.json | The full directory. A name that is neither a person nor a group then grants **nobody**, and the report counts it. |
| `readers_now`, `deny_now` | Access after a real change at the source. |

When the data has deny entries or nested groups, the sweep adds two shortcut designs (filtering on grants and ignoring deny, expanding groups only one level) and asks extra questions from the people each deny walls off. See [docs/permissions.md](docs/permissions.md).

## Quickstart from source

```bash
uv sync --all-extras
uv run pytest examples
```

Copy `examples/test_quickstart.py` and replace the adapter bodies with calls into your pipeline, pointed at **throwaway storage**.

## Two modes

- **Test mode** (`rpcheck.run`): synthetic data with planted markers, including permission changes at the source (`revoke_rate`), questions shared across people (`shared_questions`) and caches (`CachedAdapter`).
- **Audit mode** (`rpcheck.audit`): no planted data. Each context item names its sources, and your own `authorize(principal, source_id)` judges them. Reads only.
- **Audit your own pipeline, unchanged** (`rpcheck.audit_pipeline`): hooks the framework's tracing to record exactly what reaches the model.

```python
from rpcheck.capture import LlamaIndexCapture  # or HaystackCapture

with LlamaIndexCapture() as capture:  # records nodes entering response synthesis, after post-processors
    report = rpcheck.audit_pipeline(lambda who, q: engine_for(who).query(q), queries, authorize, capture)
```

`HaystackCapture` records the documents given to the prompt builder and keeps your existing tracer working. A pipeline that never builds a context is reported as `ERROR`, never `PASS`.

## Verdicts

| Verdict | Meaning |
|---|---|
| `PASS` | No forbidden marker, and callers got their own content. Read `warnings` |
| `LEAK` | Forbidden text reached the final context; `first_leak_stage` names the step if traced |
| `INCONCLUSIVE` | Callers got too little of their own content for silence to mean anything |
| `ERROR` | The adapter failed |
| `UNVERIFIABLE` | Audit only: some context could not be traced to a source your authorizer knows |

`warnings` also flags contexts that put an outside author's text next to content that author cannot see (a prompt-injection precondition).

## Reproduce the findings

```bash
uv run pytest
```

```bash
uv run python scripts/run_matrix.py
```

```bash
uv run python scripts/sensitivity.py
```

Real-model search needs `BAAI/bge-small-en-v1.5` (`onnx/model.onnx` and `tokenizer.json`, about 134 MB) downloaded to a folder of your choice:

```bash
RPCHECK_MODEL_DIR=/path/to/bge-small-en-v1.5 uv run python scripts/run_matrix.py bge
```

```bash
uv run python scripts/filter_semantics.py
```

```bash
uv run python scripts/run_v02.py
```

Real-data pilot (needs the Enron file and, for real search, the model):

```bash
RPCHECK_ENRON=/path/to/train-00000-of-00003.parquet uv run python scripts/enron_pilot.py 3
```

## Related tools

- [ContextFence by Devector](https://github.com/devectorio/contextfence) (not affiliated) tests a deployed chat endpoint against hand-written allow/deny rules in CI. The two fit together: black-box endpoint checks, plus a white-box design sweep on your data.
- Promptfoo's RAG red-team plugins judge the model's output.
- Authorization services (SpiceDB, OpenFGA, Cerbos) enforce access. This tool tests whether your pipeline honors it.

See [docs/robustness.md](docs/robustness.md) for the robustness study, [docs/findings.md](docs/findings.md) for results and limits, and [docs/fields.md](docs/fields.md) for legal, security and consumer results on real data. Every dataset is pinned and checksummed in [DATA.md](DATA.md).

Built with an AI coding agent.

## Troubleshooting

- **`PermissionError: ... refusing multiply-linked file ... nltk_cache`** on Linux: NLTK refuses hard-linked data files, and `uv` hard-links packages by default. Reinstall with `UV_LINK_MODE=copy uv sync --all-extras`.

## Questions and contact

I built and maintain this project, and I'd like to hear from you, whether it's a question, a bug, a dataset you'd like tested, or help running it on your own pipeline.

- **Ask a question or report a bug:** [open an issue](https://github.com/pesto-c/retrieval-permissions-checker/issues/new).
- **Reach me directly:** through my GitHub profile, [@pesto-c](https://github.com/pesto-c).
- **Security problems:** follow [SECURITY.md](SECURITY.md) and report privately, not in a public issue.
