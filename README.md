# RetrievalPermissionsChecker

[![CI](https://github.com/pesto-c/retrieval-permissions-checker/actions/workflows/ci.yml/badge.svg)](https://github.com/pesto-c/retrieval-permissions-checker/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

**Test whether your RAG pipeline hands the model documents a user isn't allowed to see.**

**The problem today:** many RAG pipelines already check permissions, yet they still hand the AI model documents the user isn't allowed to read. The leaks happen around the check: chunks that merge documents with different readers, filters that check who is allowed but skip who is blocked, search indexes that keep access people have since lost, and answer caches shared between users. RetrievalPermissionsChecker (`rpcheck`) records which documents reach the model for each user and checks each one against who may read it. It works inside LlamaIndex and Haystack without changing your pipeline, runs your own documents through 14 common pipeline designs, and recommends the safest one that still finds what people ask about. It handles real-world permissions: deny rules, nested groups, everyone/guests, and names it can't resolve, which grant nobody.

**Permission data used in the tests:** real access history from [Mozilla's Bugzilla](https://wiki.mozilla.org/BMO/REST) security bugs (who was on each bug's CC list, and who was removed) and from the [UCI Amazon Access Samples](https://archive.ics.uci.edu/dataset/216) (real, anonymized Amazon permission groups and removals, paired with the synthetic company in Onyx's [EnterpriseRAG-Bench](https://huggingface.co/datasets/SJChen02/EnterpriseRAG-Bench)). Court opinions from Harvard LIL's [Cold Cases](https://huggingface.co/datasets/harvard-lil/cold-cases) and [Customer Support on Twitter](https://www.kaggle.com/datasets/thoughtvector/customer-support-on-twitter) publish no access lists, so their access is modeled: matter teams from the attorneys of record, and each customer plus the brand's agents ([details](DATA.md)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/big-picture-dark.svg">
  <img alt="Current RAG pipeline problem: permission checks exist, but documents still leak around them. Before: in a typical pipeline with a permission filter, Dana's question still hands the AI model a document she is walled off from, because the filter checked a merged chunk rather than each document. After, with rpcheck: it asks questions as many users through your pipeline, unchanged, and reports each gap with its leak rate: merged chunks 61 to 97 of 100, a filter that skips blocks 92 to 100 of 100, an index not re-synced 5 of 5 removed users, a shared cache 4 to 18 of 100. The recommended design leaked 0 times in 200 runs." src="docs/img/big-picture-light.svg" width="100%">
</picture>

Many pipelines already filter by permission. rpcheck finds where documents slip past that filter on your own data, measures how often, and recommends the design that doesn't leak.

## What it found

A RAG assistant answers in two steps. First it **searches** your documents, then it **hands the best matches to the AI model** to write the answer. A **leak** in this README means a document the person asking isn't allowed to read was among the documents handed to the model. It counts even if the final answer happens not to quote it: the model has already seen it.

I tested 14 common ways of building that search step on real public data: court cases (legal), Mozilla security bug reports (security), and Twitter customer-support conversations (consumer). Each was run 10 times with different random choices. Numbers are "out of every 100 questions" ([method and full results](docs/robustness.md)).

**1. The safe design never leaked.** Store each document separately, tag it with who may read it, and have the search look only at documents the asker may read. In 200 test runs, it never handed anyone a forbidden document, and it found the document people asked about for 89 to 100 of every 100 questions.

**2. Merging documents into bigger chunks leaked on most questions.** Pipelines often combine related documents into one chunk: all cases from one court in a "precedent folder," all bugs for one product area, all tickets for one brand. If anyone involved in any piece may read the chunk, **61 to 97 of every 100 questions** handed the model something the asker wasn't allowed to see. Merging safely, so only people allowed on *every* piece can read the chunk, stopped the leaks, but then the right document was found for only 21 to 35 of every 100 questions.

**3. Forgetting "blocked" rules leaked almost every time.** Real permissions include blocks, such as a legal *ethical wall*: "this lawyer is on the team, but blocked from this one client." A search filter that checks only who is *allowed* and skips who is *blocked* gave blocked people the very documents they were blocked from on **92 of 100** of their questions in legal data, and **100 of 100** in security data. A testing tool that doesn't understand block rules reports this pipeline as having **zero** leaks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/search-index-dark.svg">
  <img alt="Detail: an ethical wall blocks Dana from 4 of the 24 documents in the index. Before: the common setup checks only who is allowed, so one of the four documents handed to the model is the walled-off Acme settlement strategy. After: with blocks applied inside the search, all four are documents she may read." src="docs/img/search-index-light.svg" width="80%">
</picture>

**4. Removing someone's access didn't stop the search from serving them.** Search indexes copy permissions when they're built. In the real Mozilla data, **5 people were removed from security bugs during July 2024. With an index built on July 1, all 5 could still pull up the bug they'd been removed from.** Re-checking permissions at the moment of each question stopped all 5, with almost no cost: 3.8 documents per question instead of 4.

**5. Shared answer caches leaked between people.** A cache keyed only on the question's wording hands the second person who asks the same question the first person's documents. That happened on **4 to 18 of every 100 questions**. Including the person in the cache key stopped it completely.

**6. If your database can't filter during the search, fetching extra results works almost as well.** Fetching 5 times as many results, then removing what the asker may not read, never leaked. It found the right document within 3 points of the safe design.

These results hold across both bge search models (small and base). The ranking of safe and unsafe designs barely moved across the 10 runs. This maps to OWASP's Top 10 for LLM Applications 2025: LLM02 Sensitive Information Disclosure and LLM08 Vector and Embedding Weaknesses. A clean result is evidence for the questions that were asked, not proof that a pipeline is secure.

## Six scenarios, before and after

The companies below are made up. The numbers come from the public-data results above, so your own results will differ. That's why the tool runs on *your* documents.

### 1. A law firm's AI research assistant

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/law-firm-dark.svg">
  <img alt="Before: the filter reads only the allowed list, so Dana gets the walled-off Acme strategy. After: the wall is applied first, and the memo is withheld." src="docs/img/law-firm-light.svg" width="80%">
</picture>

**Before.** The firm puts every matter for a given court into a shared precedent folder and indexes it for its AI assistant. An ethical wall in the document system blocks associate Dana from the Acme matter, because she used to work for Acme's opponent. The AI's search filter only reads the "allowed" list. Dana asks, *"What's our settlement position in the Acme appeal?"* The privileged Acme strategy memo is handed to the model. The firm finds out when the opposing side raises a conflict.

**After.** The firm exports its matters and walls and runs `rpcheck sweep`. The report shows the shared folder leaking on about 97 of 100 questions, and the allowed-only filter giving walled-off lawyers the walled matter on 92 of 100 of theirs. It recommends one document per matter, filtered during the search, with walls resolved first. After the change, the same test shows **0 leaks**, and lawyers still find the right case for about 90 of 100 questions. The firm adds `--check` to its release pipeline, so any future change that reopens the wall fails before it ships, and keeps the report as evidence that the wall held.

### 2. A security team's AI copilot over its bug tracker

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/security-team-dark.svg">
  <img alt="Before: the index still lists a removed contractor, so the exploit details reach the model. After: access is checked when the question is asked, and the report is withheld." src="docs/img/security-team-light.svg" width="80%">
</picture>

**Before.** Engineers ask a copilot about vulnerabilities. Its search index is rebuilt weekly. On Monday, a contractor is removed from an embargoed vulnerability report. On Wednesday they ask the copilot, *"Is the parser crash exploitable?"* The index still lists them as a reader, and the exploit details are handed to the model.

**After.** The team runs `rpcheck sweep` with each report's current access (`readers_now`). The report flags the stale index: in the Mozilla data, everyone removed from a bug could still retrieve it. The team adds a permission check at question time. Stale leaks drop to **0**, the copilot still finds the right report for 98 to 100 of every 100 questions, and it returns 3.8 documents per question instead of 4.

### 3. A consumer brand's support chatbot

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/support-bot-dark.svg">
  <img alt="Before: a cache keyed on the question hands Ben Maya's ticket. After: the cache key includes the customer, and only Ben's documents are used." src="docs/img/support-bot-light.svg" width="80%">
</picture>

**Before.** To give its support bot more context, a brand merges past tickets into one knowledge base per product, and caches answers by question wording. Customer Ben asks, *"Where's my refund?"* The model is handed Maya's ticket, with her order number and address, because she asked the same thing yesterday and her ticket sits in the same product knowledge base.

**After.** The sweep shows the merged knowledge base leaking on 65 of 100 questions and the shared cache on 7 of 100. The brand switches to one document per ticket, filtered to the customer asking, and adds the customer to the cache key. Leaks drop to **0**, and the bot still finds the customer's own ticket for 97 to 100 of every 100 questions.

### 4. A hospital's chart assistant

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/hospital-dark.svg">
  <img alt="Before: only the visit carries the sensitive label, so the diagnosis record split from it reaches a clinician who doesn't treat the patient. After: the label is copied onto every record, and the diagnosis is withheld." src="docs/img/hospital-light.svg" width="80%">
</picture>

**Before.** A health system's AI assistant answers questions from patient records stored the way the FHIR healthcare data standard does it: one record per visit, plus one per diagnosis. Addiction treatment is protected by a federal privacy rule (42 CFR Part 2), so the clinic labels those visits as sensitive. The diagnosis records split out of the visit don't carry the label. Dr. Lee, who works at the same health system but doesn't treat Sam, asks, *"Has Sam had alcohol or drug use problems?"* Sam's opioid dependence diagnosis is handed to the model.

**After.** The hospital runs `rpcheck sweep` on its records (tested here with synthetic Synthea patients). The report shows the label gap leaking on 8 of 100 questions when records are split by diagnosis, versus 6 of 100 when records are kept per visit. It also shows that letting anyone on a patient's care team see the whole chart leaks on 69 of 100. The hospital copies the sensitive label onto every record and filters each record during the search. Leaks drop to **0**, and clinicians still find the right record 97 times in 100.

### 5. A security operations copilot over login and USB logs

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/security-ops-dark.svg">
  <img alt="Before: permissions are copied into the index once a quarter, so a person who left still reads their restricted logs. After: access is checked when the question is asked, and only IT admins can read them." src="docs/img/security-ops-light.svg" width="80%">
</picture>

**Before.** A company's security team lets staff ask a copilot about their own device activity, and restricts the logs of anyone who leaves to IT admins. The copilot's index copies permissions once a quarter. Jordan leaves in March and their logs are restricted. Jordan's account in the copilot still works, so they ask, *"What did I copy to USB drives last week?"* The index still lists them as a reader, and the after-hours USB records are handed to the model.

**After.** The team runs the sweep with each log's current access (`readers_now`) at several re-sync delays (tested here with the CERT insider-threat logs and their real departures). The report turns into a deadline: 2 of 100 questions leak with a monthly re-sync, 14 of 100 with a quarterly one, and 29 of 100 after six months. The team checks access when each question is asked. Leaks drop to **0**, and the copilot still finds the right log 100 times in 100.

### 6. A fintech's complaints assistant

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/fintech-dark.svg">
  <img alt="Before: one namespace per company with no per-complaint check, so Omar's question pulls up Priya's complaint. After: each complaint is filtered to its consumer and the company's team during the search." src="docs/img/fintech-light.svg" width="80%">
</picture>

**Before.** A fintech app's AI assistant answers consumers' questions about complaints they've filed. Its vector store keeps one namespace per financial company, a common multi-tenant pattern, and checks nothing inside a namespace. Omar asks, *"What happened with my blocked transfer?"* Priya filed a complaint about the same company last week, and her complaint, with her account details, is handed to the model.

**After.** The sweep runs on the fintech's complaints (tested here with public CFPB complaint data). It shows the namespace-only design leaking on 65 of 100 questions, and an answer cache shared by everyone on 59 of 100. The fintech keeps its namespaces but filters each complaint to its consumer and the company's team during the search, and keys the cache per person. Leaks drop to **0**, and consumers still get their own complaint 100 times in 100.

> **Questions, ideas, or want to try this on your own pipeline?** Reach out: [open an issue](https://github.com/pesto-c/retrieval-permissions-checker/issues/new) or contact me through my GitHub profile, [@pesto-c](https://github.com/pesto-c). I'm happy to help.

## Try it on your own documents

```bash
pip install "retrieval-permissions-checker[llamaindex] @ git+https://github.com/pesto-c/retrieval-permissions-checker"
```

See it work first on a small made-up law firm. It takes under a minute and needs no data, account or API key:

```bash
rpcheck demo
```

Then check your own export for lost permissions, and run the sweep:

```bash
rpcheck validate my_docs.jsonl --groups groups.json
```

```bash
rpcheck sweep my_docs.jsonl --groups groups.json --out report.md
```

Add `--json results.json` for other tools, or `--junit rpcheck.xml` for CI test dashboards. Your documents stay on your machine: rpcheck makes no network calls of its own and reports never include document text. The first sweep downloads one public tokenizer file; see [what rpcheck sends and stores](docs/privacy.md) for details and offline use.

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

See [docs/robustness.md](docs/robustness.md) for the robustness study, [docs/findings.md](docs/findings.md) for results and limits, [docs/fields.md](docs/fields.md) for legal, security and consumer results on real data, and [docs/composite.md](docs/composite.md) for an enterprise test set with real Amazon access groups and revocations. Every dataset is pinned and checksummed in [DATA.md](DATA.md).

Built with an AI coding agent.

## Troubleshooting

- **`PermissionError: ... refusing multiply-linked file ... nltk_cache`** on Linux: NLTK refuses hard-linked data files, and `uv` hard-links packages by default. Reinstall with `UV_LINK_MODE=copy uv sync --all-extras`.

## Questions and contact

I built and maintain this project, and I'd like to hear from you, whether it's a question, a bug, a dataset you'd like tested, or help running it on your own pipeline.

- **Ask a question or report a bug:** [open an issue](https://github.com/pesto-c/retrieval-permissions-checker/issues/new).
- **Reach me directly:** through my GitHub profile, [@pesto-c](https://github.com/pesto-c).
- **Security problems:** follow [SECURITY.md](SECURITY.md) and report privately, not in a public issue.
