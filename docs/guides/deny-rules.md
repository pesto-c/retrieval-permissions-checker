# Do vector database metadata filters handle deny rules?

**Short answer:** usually not by themselves. The common pattern is an allow-list of users or groups in each chunk's metadata, filtered with "contains". Deny rules, such as ethical walls or "everyone except this person", have to be applied before indexing or by a separate check. When that step is dropped, the walled-off person gets the walled document.

## What the documentation shows

- Microsoft Graph's ACLs for external content have grant and deny entries, and **deny wins** ([Microsoft Learn](https://learn.microsoft.com/en-us/graph/api/resources/externalconnectors-acl)).
- Qdrant's tutorial on fine-grained RAG permissions pairs payload filters with SpiceDB, which checks each document ID outside the database ([Qdrant](https://qdrant.tech/documentation/tutorials-build-essentials/fine-grained-rag-permissions-qdrant-spicedb/)).
- I found no Qdrant or Weaviate documentation for deny clauses inside the filter itself (checked December 2026).

## What happens when deny is dropped

Measured with RetrievalPermissionsChecker on public legal and security data with modeled walls, over 10 seeds with bge-small search ([results](../robustness.md)):

| | Legal | Security |
|---|---|---|
| Walled-off people who got the walled matter | **92%** of their questions | **100%** |
| All questions that leaked | 48% | 42% |
| The same pipeline, scored by a tester without deny support | 0% | 0% |

The last row is the trap. If your permissions are flattened to grants before testing, a test can't see this leak.

## How to handle it

1. Resolve effective readers as grants minus denies, with groups expanded to any depth, **before** writing metadata.
2. Or filter on grants and check each candidate against the authorization service after the search, fetching extra results to make up for what gets filtered out.
3. Treat names you can't resolve as granting nobody, and count them.
4. Test it with deny entries in the data:

```bash
rpcheck sweep docs.jsonl --groups groups.json
```

Rows can carry `"deny": ["opposing-team"]`. The sweep adds a "deny entries ignored" design, plus questions asked by exactly the walled-off people. See the [permissions input](../permissions.md).
