# What common RAG infrastructure choices cost: seven fields, 20 seeds, two search models

This run tests the building blocks companies actually use, not only idealized designs. It covers all seven fields: the
original legal, security (Bugzilla) and consumer fields, and the newer healthcare, insider-threat and fintech fields. Each
runs over 20 seeds with lexical search and with a real embedding model (bge-small-en-v1.5), and some also at top 8. That
makes 1,400-3,540 questions per field and setup. The full matrix is in `results/summary.md`, and each run's table with 95%
intervals is in `results/runs/`.

New setups, each modeled on infrastructure in wide use (sources at the end):

| setup | what it stands for |
|---|---|
| namespace per container, no per-record check | One vector-store namespace per tenant, patient or matter (the Pinecone-style multi-tenant pattern). Search stays inside the right namespace but does not check each record. |
| semantic cache, shared / per person | A GPTCache-style cache: a question similar to an earlier one (cosine at least 0.9) reuses that answer's context. |
| filter after search, 2x / 3x / 10x over-fetch | Post-filtering through an authorization service such as OpenFGA, fetching 2-3x extra candidates as its guide suggests, plus 10x. |
| re-sync lag | How long the index goes without re-reading permissions, using real departures (CERT) and real insurer changes (Synthea). |

## Findings

**1. Namespaces isolate tenants, not people.** Every field with more than one person in a container leaked with one
namespace per container. With bge, the rates were:

| fintech | consumer | legal | healthcare (per visit) | security | insider |
|---|---|---|---|---|---|
| 65% | 64% | 74% | 74% | 46% | 17% |

A company namespace keeps company A's agents out of company B's data. It does nothing for one consumer versus another
inside company A. In healthcare, a patient namespace is the same thing as the "open chart" filter, and the numbers match.
Use namespaces for tenant isolation, together with a per-record check.

**2. Sharing a semantic cache is at least as bad as sharing an exact-match cache, and it can be worse.** A shared semantic
cache leaked on 59% of fintech questions with bge (exact-match: 55%). With lexical search it leaked on 31% of healthcare
questions (exact-match: 26%) and 26% of insider questions (exact-match: 17%). In the other bge runs the two were about equal. Questions written
differently still hit another person's cached answer. A per-person semantic cache leaked on 0% of questions in every field,
and it kept the same "found" rate. The fix is the cache key, not the cache.

**3. The usual 2-3x over-fetch does not rescue post-filtering when readable items are rare.** Share of questions that found
the right item (bge, top 4):

| field | filter inside search | after search | 2x | 3x | 5x | 10x |
|---|---|---|---|---|---|---|
| healthcare, FHIR resources | 97% | 45% | 58% | 76% | 82% | 89% |
| fintech | 100% | 48% | 51% | 52% | 57% | 64% |
| legal | 58% | 43% | 48% | 51% | 53% | 54% |
| security (Bugzilla) | 99% | 99% | 99% | 99% | 99% | 99% |
| insider | 100% | 98% | 98% | 98% | 99% | 99% |

Post-filtering never leaked. Its cost is missed answers, and the cost depends on the data. In fields where each person may
read a small slice of near-identical records (fintech complaints, FHIR resources), even 10x falls short of filtering inside
search. In fields where the user's own records rank first anyway (security, insider), post-filtering is free.
**Measure your own data before choosing.**

**4. The search model changes the cost of post-filtering, not the leaks.** On insider logs, filtering after search found
the right person 33% of the time with lexical search and 98% with bge. Leak rates in the unsafe setups were mostly similar
across the two models; the no-filter control differed the most. A retrieval-quality upgrade can hide a design problem; it doesn't remove it.

**5. More context means more exposure.** Going from top 4 to top 8 with bge raised these leak rates:
- whole-record documents readable by anyone on them: healthcare FHIR 86% to 92%, insider 34% to 45%;
- stale access in fintech: 11% to 17%.

Safe setups stayed at 0%.

**6. How often to re-sync permissions: a measurable deadline.** Leaks from stale access, by time since the last re-sync
(lexical, 10 seeds):

| time since index | insider (real departures) | healthcare (real insurer changes) |
|---|---|---|
| 1 month | 1.6% (0.9-3.0) | 0.0% (0.0-0.2) |
| 2 months | 9.1% (7.1-11.5) | |
| 3 months | 14.3% (11.9-17.1) | 0.0% (0.0-0.2) |
| 6 months | 28.6% (25.6-31.7) | 0.6% (0.3-1.1) |
| 9+ months | 33.3% (30.3-36.5) | |
| 12 months | | 4.6% (3.7-5.7) |
| 23 months | | 8.5% (7.3-9.9) |

How quickly people leave sets the re-sync deadline. In an organization with staff turnover, a monthly re-sync already
leaks. A health plan's membership changes slowly, so quarterly holds there. Two caveats: insider levels off because each
sample holds at most 30 people who left, and more people leaving also means more questions from people who left.
Checking access at query time leaked 0% at every lag.

## What to build, by the numbers

1. **Check each record's permissions inside the search.** It is the only setup that leaked 0% while finding the most, in
   all seven fields, both search models and both top-k values (0 leaks in 1,400-3,540 questions per field).
2. **Key every cache by person**, semantic caches included.
3. **Use namespaces for tenants**, and never as the only check.
4. **Check revocations at query time,** or set the re-sync interval from your own turnover data.
5. **Post-filtering is acceptable** only where measurements show the user's records rank first (here: security and insider).

## Limits

- The text is real for legal, security, consumer and fintech. It is synthetic for healthcare and insider (generated data).
- Permissions are modeled where the data has none (see DATA.md).
- Seeds re-draw questions over fixed data, so the intervals are somewhat narrower than fully independent samples would give.
  Every comparison above also holds in the per-seed ranges in `results/runs/`.
- Measured: whether restricted text reached the model's context. The answers themselves are not judged.

Sources: [Microsoft semantic index for Copilot](https://learn.microsoft.com/en-us/microsoftsearch/semantic-index-for-copilot),
[SharePoint Copilot best practices](https://learn.microsoft.com/en-us/sharepoint/sharepoint-copilot-best-practices),
[Mitigate oversharing for Copilot](https://techcommunity.microsoft.com/blog/microsoft365copilotblog/mitigate-oversharing-to-govern-microsoft-365-copilot-and-agents/4448744),
[OpenFGA RAG authorization](https://openfga.dev/docs/modeling/agents/rag-authorization),
[Metadata filtering for RAG permissions](https://fast.io/resources/metadata-filtering-for-rag-permissions/),
[Filter retrieval by permission first](https://dev.to/tridaai/filter-retrieval-by-permission-first-4963),
[Timing side channels in LLM serving, GPTCache](https://arxiv.org/html/2409.20002),
[Key collisions in semantic caches](https://arxiv.org/pdf/2601.23088).
