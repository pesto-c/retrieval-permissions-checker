# contextfence (working name, v0.2 development)

Asks one question about a retrieval pipeline: **can content a caller is not allowed to see reach the model?**

A `PASS` means no planted marker was seen in the scenarios that ran. It does not mean the pipeline is secure.

## Quickstart

```bash
uv sync --all-extras
uv run pytest examples
```

Copy `examples/test_quickstart.py` and replace the adapter bodies with calls into your pipeline, pointed at **throwaway storage**.

## Try it on your own documents

```bash
contextfence sweep my_docs.jsonl --out report.md
```

One row per permission unit: `{"id": "...", "text": "...", "readers": ["ana", "finance"], "container": "thread-or-page"}` (CSV works too, readers separated by `;`). Add `--groups groups.json` to expand group names into members and `--questions q.jsonl` to use your own questions; otherwise questions are generated. The sweep runs your data through 11 common designs (per record or per thread, filter inside or after search, whole-thread expansion, caches, revoked access with and without a re-sync) and recommends the leak-free design that most often finds the topic asked about. `--check "<setup>"` exits 1 if that design leaks, for CI. Settings can live in a TOML file passed with `--config`.

## Two modes

- **Test mode** (`cf.run`): synthetic data with planted markers, including permission changes at the source (`revoke_rate`), questions shared across people (`shared_questions`) and caches (`CachedAdapter`).
- **Audit mode** (`cf.audit`): no planted data. Each context item names its sources, and your own `authorize(principal, source_id)` judges them. Reads only.
- **Audit your own pipeline, unchanged** (`cf.audit_pipeline`): hooks the framework's tracing to record exactly what reaches the model.

```python
from contextfence.capture import LlamaIndexCapture  # or HaystackCapture

with LlamaIndexCapture() as capture:  # records nodes entering response synthesis, after post-processors
    report = cf.audit_pipeline(lambda who, q: engine_for(who).query(q), queries, authorize, capture)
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
CONTEXTFENCE_MODEL_DIR=/path/to/bge-small-en-v1.5 uv run python scripts/run_matrix.py bge
```

```bash
uv run python scripts/filter_semantics.py
```

```bash
uv run python scripts/run_v02.py
```

Real-data pilot (needs the Enron file and, for real search, the model):

```bash
CONTEXTFENCE_ENRON=/path/to/train-00000-of-00003.parquet uv run python scripts/enron_pilot.py 3
```

See [docs/findings.md](docs/findings.md) for results and limits.

Built with an AI coding agent.
