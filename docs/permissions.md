# Messy permissions

Real permissions are rarely a clean list of readers per document. rpcheck accepts the patterns that real tenants have and resolves them to the people who may read each row. Leaks are judged against that resolved list.

## Input

| Field or name | Meaning |
|---|---|
| `readers` | People, groups, `everyone` or `everyone_except_guests` who are granted access. |
| `deny` | People or groups removed from the grant. Deny wins over grant. |
| `readers_now`, `deny_now` | Access after a real change at the source, for the stale-index designs. |
| groups.json: `"group": [members]` | Members may be people or groups, to any depth. Cycles are safe. |
| groups.json: `"$people": [...]` | The full directory. With it, a name that is neither a person nor a group is unknown and grants **nobody** (fail closed). The report counts unknown names so you can fix the export. Without it, unknown names are taken as people. |
| groups.json: `"$guests": [...]` | People or groups that `everyone_except_guests` leaves out. |

The model follows Microsoft Graph's ACLs for external content: grant and deny entries for a user, group, everyone or everyone except guests, where deny takes precedence ([Microsoft Learn](https://learn.microsoft.com/en-us/graph/api/resources/externalconnectors-acl)).

## Why these patterns

| Pattern | Where it is documented |
|---|---|
| Org-wide groups such as "Everyone except external users", public sites, "everyone" as the default sharing option | Microsoft's Copilot guidance for SharePoint ([Learn](https://learn.microsoft.com/en-us/sharepoint/sharepoint-copilot-best-practices), [conference deck](https://adoption.microsoft.com/files/microsoft-365-community-conference/2026/pdf/MS88%20-%20Secure%20and%20Govern%20Microsoft%20365%20Copilot.pdf)) |
| Deny entries that override grants | Microsoft Graph connector ACLs (above) |
| Groups that need resolving, and names that match no one | Glean runs a separate identity crawl for users, groups and memberships ([Glean](https://developers.glean.com/libraries/indexing-sdk/permissions)) |
| Inheritance information missing from file permissions | SharePoint and OneDrive for Business don't return `inheritedFrom` ([Graph](https://learn.microsoft.com/en-us/graph/api/resources/permission)) |
| Permission changes that arrive late | Connector crawl schedules differ, and some have no real-time sync ([Glean, Lexion connector](https://docs.glean.com/connectors/custom/connector-guides/lexion)) |
| Allow-list metadata filters with deny handled outside the database | Qdrant's tutorial pairs payload filters with SpiceDB ([Qdrant](https://qdrant.tech/documentation/tutorials-build-essentials/fine-grained-rag-permissions-qdrant-spicedb/)). I found no Qdrant or Weaviate documentation for deny clauses inside the filter. |

## Two shortcut designs the sweep adds

When the data has deny entries or nested groups, the sweep adds two designs that stand in for common shortcuts:

- **per record, deny entries ignored:** the filter uses only the grants. This is what an allow-list-only metadata filter does when the deny step is dropped.
- **per record, nested groups not expanded:** groups are expanded one level, so a member of a subgroup doesn't match. This is what storing group IDs without resolving nesting does.

The sweep also asks extra **"denied" questions**: each person a deny entry walls off asks about the topic they are walled from. The wording is reused from an existing question about the topic, or else taken from the topic's first line. Random questions rarely come from exactly those people.

## The messy overlay used in the experiments

`rpcheck.datasets.messy.messy_permissions` lays modeled patterns over real rows whose readers are people. The text and real readers stay as they are:

- each container gets a team group, made of nested pod groups;
- 30% of topics are also shared with their team group, and 30% of those keep only the team grant;
- half of the shared topics wall off one or two team members who aren't on the topic, with deny entries;
- 5% of the other topics go to everyone except guests, and 5% of people are guests;
- 2% of topics also name a group that no longer exists;
- a later snapshot (`readers_now`) gets the same grants, so only real removals differ.

Every share can be set to 0 to test one pattern at a time. These patterns are modeled, not observed in a real tenant.
