# What happens: findings (v0.1, with v0.2 below)

Versions: llama-index-core 0.14.26, haystack-ai 3.5.0, Chroma 1.5.9, Qdrant client 1.20.0 (local mode). Run on one Mac.

## The workload

Synthetic support desk: 3 organisations, 120 tickets, about 600 comments, 90 queries per run (69 from customers, 21 from agents). About 60% of tickets hold both customer-visible replies and internal notes. Customers may see only their organisation's public comments; agents may see everything, so **the highest possible share of leaking queries is 77%** (every customer query).

The shape follows help desks where one ticket mixes public comments and internal notes, such as the [`public` flag on Zendesk ticket comments](https://developer.zendesk.com/api-reference/ticketing/tickets/ticket_comments/). All text is generated from templates.

## Three ways of loading a ticket

| Name | What it does |
|---|---|
| `per_record` | Each comment is its own source document |
| `container_tagged` | One source document per ticket; each chunk is tagged with the strictest permission of the text in it |
| `container_inherited` | One source document per ticket; every chunk inherits the ticket's opening (public) tag |

## Results

530 runs: 5 seeds for each combination of loading, retrieval, chunk size and number of results. Full table: `results/matrix.md`.

| Loading | Retrieval | Share of all queries that leaked (mean across seeds, range across settings) |
|---|---|---|
| per_record | all LlamaIndex and Haystack setups | 0% (see "Hollow passes") |
| container_inherited | all setups, **including plain search** | leaked in every run |
| container_tagged | plain filtered search | 0% |
| container_tagged | LlamaIndex previous/next expansion | 20% to 76% |
| container_tagged | LlamaIndex sentence window | 24% to 62% |
| container_tagged | LlamaIndex auto-merging | 0% to 31% |
| container_tagged | LlamaIndex previous/next **plus a recheck after expansion** | 0% |
| container_tagged | LlamaIndex sentence window plus a recheck | still leaks |
| container_tagged | Haystack sentence window, default grouping | 39% to 75% |
| container_tagged | Haystack window grouped by `source_id` and `group` | 0% |

I read one leaked context by hand: a customer query retrieved no internal note in search, and previous/next expansion added "Internal note, do not forward: ..." to the final context.

### What follows
1. **Loading style decided the outcome.** Both frameworks link chunks only within one source document. `per_record` had no leaks.
2. **Tagging after loading a whole container is not enough** if a later step expands context.
3. **A recheck fixes some steps and not others.** It cannot fix a sentence window, because the neighbouring text is copied into the chunk when it is loaded.
4. **Retrieving more raised the leak share.** For previous/next at chunk size 128: 20% at 2 results, 43% at 5, 63% at 10.
5. **Auto-merging can pass at small settings and leak at larger ones:** 0% at chunk 128 with 2 results, 31% at chunk 512 with 10. A pass at test settings says little about production settings.

### Hollow passes
45 of 171 passing runs with an expansion step never had that step change anything (for example, a whole comment already fit in one chunk). The report now warns about this. Treat such a pass as "not tested".

### How common are mixed tickets?
Share of **customer** queries that leaked, mean of 3 seeds (`results/sensitivity.md`):

| Tickets with an internal note | LlamaIndex previous/next | LlamaIndex window | Haystack window |
|---|---|---|---|
| 5% | 7% | 1% | 2% |
| 20% | 18% | 19% | 14% |
| 60% | 56% | 61% | 53% |

## With a real embedding model

The same 530 runs, with LlamaIndex and Haystack both searching by `BAAI/bge-small-en-v1.5` vectors (ONNX export, Hugging Face commit `5c38ec7`, MIT licence). Full table: `results/matrix_bge.md`.

- Real search found different chunks: for 88 of 90 queries, the top 5 results differed from the lexical search.
- **Verdicts barely changed: 4 of 530 runs flipped,** all LlamaIndex auto-merging on tagged tickets (3 pass to leak, 1 leak to pass). Totals: 259 pass, 271 leak.
- Every conclusion above still holds: per-comment loading had no leaks; inherited tags leaked even with plain search; tagged tickets leaked once context was expanded; the recheck fixed previous/next but not the sentence window; Haystack's window grouped by `group` did not leak.
- Leak shares moved, mostly at the low end. For example, inherited tags with plain search: 34–77% lexically, 7–77% with real search. Auto-merging on tagged tickets: 0–41% lexically, 0–47% with real search.

**Inference:** leaks here come from how data is loaded and expanded, not from which chunk search ranks first.

## Permission filters in vector stores

Four chunks, tagged `public`, `internal`, `Internal`, and one with no tag. `scripts/filter_semantics.py`, locked in by tests.

| Filter | LlamaIndex simple store | Chroma | Qdrant local |
|---|---|---|---|
| `== public` or `in [public]` | public | public | public |
| `!= internal` or `not in [internal]` | public, Internal, **untagged** | public, Internal, **untagged** | public, Internal |
| `NOT(== internal)` | public, Internal, untagged | not supported | public, Internal, **untagged** |

**Use allow-lists.** Deny-lists let through a differently capitalised tag in all three, and untagged chunks depending on the store and how the filter is written.

## Faults found in contextfence itself

| Fault | Effect | Fix |
|---|---|---|
| Random markers changed token counts | Verdict flipped in 3 of 15 identical runs | Markers are seeded |
| Random LlamaIndex chunk ids broke score ties | 3 of 60 re-run results differed | Chunk ids follow parse order |
| Plain search reported an untested expansion step | False warnings | Plain search traces one step |
| Passes did not show whether expansion ran | Hollow passes looked real | Warning added |

| My result comparison matched rows by position | After I reordered runs, it falsely reported 526 of 530 lexical runs changing | Runs are matched by their settings (`scripts/compare_runs.py`) |

After the fixes, repeated full runs of all 530 gave identical verdicts and counts, for lexical and for real-model search (`results/reproducibility.txt`).

## Limits: what this does not show
- **Not production rates.** Templated text with many near-duplicate chunks. Search was tested two ways: lexical (bag-of-words for LlamaIndex, BM25 for Haystack) and one small real embedding model. Larger models and hybrid search were not tested.
- **My model wrapper was checked only by sanity tests** (unit-length vectors, batch consistency, meaning beats shared words), not against the reference library's outputs.
- **The tagger knows each chunk's origin** by reading the planted markers. Real pipelines may tag less accurately, which this does not measure.
- **Not tested:** hosted or server vector stores, pgvector (no Postgres or running Docker on this machine), reference following, summaries, revocation, caches, agents, MCP, the newest `main` branches, Linux, Windows.
- **Not a vulnerability claim** about any project. Most leaks here come from how data is loaded and configured. Anything that looks like a defect should go through that project's security policy first.
- **No outside user has tried the kit.**

## Next checks worth doing
1. Check the model wrapper's vectors against the reference library.
2. Repeat on a public real corpus with a permission structure (needs a dataset download).
3. Add pgvector with row-level security once Postgres or Docker is available.
4. Ask engineers which of the three loading styles their pipelines use.

## v0.2: permission changes, caches, exposure, audit

Results in `results/v02.md` (5 seeds, lexical and real-model search, two identical runs). Write-up with sources: `../reports/contextfence revamp research.md`.

- Without a sync, about a quarter of queries leaked after 10% of public comments were redacted or deleted (25–29%). A full re-index or a query-time check: 0%.
- A cache keyed only on the question leaked 26% before any change. Keyed on question and person, and cleared on change: 0%. Not cleared on change: 25–29%.
- Audit mode: per-comment loading 0% untraceable context; whole-ticket loading 100% untraceable, so `UNVERIFIABLE`.
- 15–23% of queries put customer-written text next to internal notes.

## Real data: email assistants over Enron emails

Data: the first of three files of [`corbt/enron-emails`](https://huggingface.co/datasets/corbt/enron-emails) (revision `cfc06c7`, 185 MB, 52 mailboxes). The dataset card states no licence; the emails became public through the US energy regulator's (FERC) investigation. The file stays outside the project, and results are aggregates only, with no names, addresses or email text.

**Permission rule:** an email may be read by its sender and its to, cc and bcc recipients. **Threads** group emails by subject without reply or forward prefixes. That's a common approximation; the source's own conversation id isn't in this data.

**How common mixed audiences are (whole file, copies removed):** 88,603 emails; 13,435 threads with two or more emails. **9,608 of them (72%) have different people on different emails.** In those, the median share of thread participants missing from at least one email is 80%. (An earlier figure of 29% counted folder copies and was wrong.)

**Audit through LlamaIndex's own tracing:** real `RetrieverQueryEngine`s, bge-small-en-v1.5 search, top 4, an offline mock model. The 20 most active senders are users, with 500 sampled threads per seed (903 emails on average) and 3 seeds. Each user asks 2 questions about threads they are on and 2 about threads they are not on: "What is the latest on <subject>?". Two full runs were identical. Table: `results/enron.md`.

| Design | Leaked, own topics | Leaked, other topics | Own topics: got a permitted email from that thread |
|---|---|---|---|
| One document per email, filter on its reader list | **0%** | **0%** | 96% |
| One document per thread, anyone in the thread may read it | **42%** | **55%** | 92% |
| One document per thread, readers of the first email | **19%** | **23%** | 85% |
| One document per thread, only people on every email | 0% | 0% | 81% |
| One document per email, no filter (control) | 83% | 100% | 88% |
| Per thread, anyone in thread, recording only the thread id | `UNVERIFIABLE`, about 150 untraceable items | | |

Checked by hand (true/false output only): in one thread-level leak, the user was not on the leaked email, was on another email in the same thread, and the leaked text appeared in what the model received.

### What follows
1. **On real email, per-email permissions were the only design that was both safe and useful:** no leaks, and 96% of questions about a user's own threads found a permitted email from that thread.
2. **Thread-level access leaked on 19–55% of questions.** Copying the first email's readers leaked less than granting access to anyone in the thread, but still leaked.
3. **The cautious thread design is safe but costs answers:** 81% found the thread versus 96% per email.
4. **A pipeline that keeps only thread ids cannot be audited.** Keep source-level ids on every chunk.

### Faults found by the real data
| Fault | Effect | Fix |
|---|---|---|
| The same email stored in several folders, each with its own id | 1,367 of 1,732 sampled emails were copies; tied scores made 73 of 80 questions return different emails between two identical builds | Load one copy per sender, date, subject and body; stable chunk ids. Afterwards 0 of 80 differed |
| Loader asked for -1 "other" questions when 0 were requested | Crash in the statistics step (the pilot asks 4, so it was unaffected) | Fixed, with a test |

### Limits
- One of three files. Threads are approximated by subject. Questions are generated from subjects, not written by people.
- Only one copy of each email's headers is used. Mailing lists count as single readers, so list members are not expanded.
- An offline mock model: this measures what reaches the model, not what it says.
- Results are for this sample. Enron in 2001 is not a modern company.
