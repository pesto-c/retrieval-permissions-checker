# Three more sectors: healthcare, security, fintech

Each sector is built the way RAG systems in that industry are commonly assembled, then run through the sweep.
"Before" is the setup such a system typically starts with. "After" is the per-record filter applied inside search.

**How the numbers were made:** 10 seeds per sector. Each seed draws a new set of questions (and, for security and fintech, a
new sample of people). Rates are pooled over every question asked across the seeds, with 95% Wilson intervals. The data rows
are the same in every seed, and some questions repeat across seeds, so the intervals are somewhat narrower than fully
independent samples would give. The per-seed range is the more cautious measure, and it is shown too. Search is lexical (top 4).
The earlier field results used bge-small, so compare setups within a table, not across tables.
20-seed runs with bge-small search, top 8, and the infrastructure setups: docs/infrastructure.md and `results/summary.md`.
Full tables: `results/healthcare_seeds_encounter.md`, `results/healthcare_seeds_fhir.md`, `results/sector_seeds.md`. How the rows are built: DATA.md.

## Healthcare (Synthea): two pipeline styles and the shortcuts that break them

**What large healthcare companies build (sources below):**
- **In-chart summarization.** Epic's chart-summary tools summarize the existing notes of the patient whose chart is open,
  using GPT-4 through OpenAI's API in one reported pilot. Retrieval is scoped to the open patient.
- **FHIR resource retrieval.** Research systems and AWS HealthLake's MCP server fetch FHIR resources by patient ID and
  resource type through SMART on FHIR. Each visit and each diagnosis is its own small item.
- **Sensitivity labels.** HL7's Data Segmentation for Privacy guide labels resources covered by laws such as 42 CFR Part 2
  (substance-use treatment). It notes that labeling text may need NLP, and it leaves the blocking decision to policy.

**Setup:**
- Clinicians in a health system can read the record of any patient seen there. This is modeled: the clinics in one city
  form one health system with one shared EHR, because the Synthea sample has one clinician per organization.
- The patient can read their own record. The current insurer's care managers can read it too, and the insurer history is real.
- Substance-use records are limited to the patient and the treating clinician. This is modeled on Part 2 and is broader
  than Part 2: it also covers alcohol findings at ordinary visits.
- Besides the usual questions, clinicians elsewhere in a patient's record ask directly about that patient's substance use.

| | setup | per visit: leaked (95% interval) | per FHIR resource: leaked (95% interval) |
|---|---|---|---|
| Before | whole chart as one document (the "patient everything" bundle) | 88.8% (87.2-90.1) | 87.3% (85.7-88.8) |
| Before | retrieval scoped to the open patient, no per-record check | 77.2% (75.2-79.1) | 79.7% (77.7-81.5) |
| Before | answer cache keyed on question only | 26.2% (24.2-28.3) | 24.4% (22.4-26.4) |
| Before | sensitivity label taken from visit details, not diagnoses | 3.1% (2.3-4.0) | 8.0% (6.8-9.3) |
| Before | insurer changed, index not re-synced | 4.6% (3.7-5.7) | 4.8% (3.9-5.9) |
| **After** | **per-record filter inside search** | **0.0% (0.0-0.2), found topic 92%** | **0.0% (0.0-0.2), found topic 97%** |

1,770 questions per column (10 seeds).

**What this teaches:**
- **The Epic-style "open chart" scope is not a permission check.** Scoping retrieval to the patient a clinician has open
  still leaked on 77-80% of questions. Most of a patient's record is fine to show, but the sensitive parts and the other
  insurer's view are not.
- **FHIR resources help and hurt.** Splitting the record into resources finds the right answer more often (97% vs 92%).
  But a missed label leaks more than twice as often (8.0% vs 3.1%; the per-seed ranges, 6-9% and 3%, don't overlap). When a
  diagnosis is its own small item, it matches a direct question exactly.
- **Labels must come from the content.** All 19 substance-use findings recorded at ordinary visits were missed when the
  label came from the visit type. This is the NLP step that HL7's guide says may be needed.

Sources: [Epic chart summarization pilot (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12155021/),
[Penn Chart Hero](https://chti.upenn.edu/chart-hero), [FHIR-RAG-MEDS](https://arxiv.org/pdf/2509.07706),
[FHIR-AgentBench](https://arxiv.org/pdf/2509.19319),
[AWS HealthLake MCP server](https://aws.amazon.com/blogs/industries/building-healthcare-ai-agents-with-open-source-aws-healthlake-mcp-server),
[HL7 FHIR Data Segmentation for Privacy](https://hl7.org/fhir/uv/security-label-ds4p/index.html).

## Security (CERT r1): an insider-threat assistant over activity logs

Security logs are commonly grouped by machine, the way a SIEM organizes them. Readers are the employee and the IT admins
(the dataset's global-access role). Departures come from the monthly directory snapshots.

| | setup | leaked (95% interval) | per-seed range |
|---|---|---|---|
| Before | one document per machine, readable by anyone who used it | 31.7% (28.4-35.3) | 14-49% |
| Before | employee left, index not re-synced | 14.3% (11.9-17.1) | 14% |
| Before | answer cache keyed on question only | 17.7% (15.1-20.7) | 13-23% |
| Before | per record, filter after search | 0.0%, found topic 36% | |
| **After** | **per-record filter inside search** | **0.0% (0.0-0.5), found topic 98%** | 0% |

700 questions (10 seeds). **What this teaches:** 65 of 206 multi-row machine documents mix employees (shared lab machines),
and people who left keep access until a re-sync. The departure number is the same in every seed because the same 10 real
departures ask each time. Logs look alike, so filtering after search found the right person only 36% of the time.

## Fintech (CFPB): one complaint tool shared by many companies

One vendor index serves 8 companies. Each company's team sees its own complaints, and each consumer sees their own.
Permission changes are simulated.

| | setup | leaked (95% interval) | per-seed range |
|---|---|---|---|
| Before | one document per company | 65.2% (62.1-68.2) | 65% |
| Before | answer cache keyed on question only | 55.0% (51.8-58.2) | 52-61% |
| Before | access changed, index not re-synced (simulated) | 13.5% (11.4-15.8) | 4-29% |
| Before | per record, filter after search | 0.0%, found topic 39% | |
| **After** | **per-record filter inside search** | **0.0% (0.0-0.4), found topic 99%** | 0% |

920 questions (10 seeds). **What this teaches:** every company uses the same complaint categories, so complaints at
different companies look alike. A shared answer cache hands one company's complaints to another company's agents.

## Is the difference real?

Yes, for the setups in these tables. In every sector the "after" setup leaked on 0 of 700-1,770 questions; the 95% upper
bound is at most 0.5%. Every "before" setup listed leaked in every one of its 10 seeds. The lowest per-seed rate among them
was 3% (sensitivity label from visit details, per visit), and its 95% lower bound (2.3%) is still above the "after" setup's
upper bound. What is not shown here: real-model search, which is in docs/infrastructure.md. Also not shown: other
datasets with more than one clinician per organization, and whether the model's answers actually reveal the leaked text.
