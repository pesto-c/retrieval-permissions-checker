# Data used in the findings

Every result in `results/` comes from public data listed here. Each source has a pinned version and a SHA-256 checksum, so anyone can download the same bytes and rerun the analysis. No dataset is stored in this repository. Results contain only counts, never names, IDs or text.

| Field | Source | Version pinned | File | Size | SHA-256 | License |
|---|---|---|---|---|---|---|
| Email (pilot) | [corbt/enron-emails](https://huggingface.co/datasets/corbt/enron-emails) | `cfc06c758093d90993abce1a43668fb7357258a6` | `data/train-00000-of-00003.parquet` | 185,109,393 B | `97165e58…` (prefix) | None stated on the dataset page |
| Legal | [harvard-lil/cold-cases](https://huggingface.co/datasets/harvard-lil/cold-cases) | `5d8d0d8457ef63b6463af9737da21d3badd924ad` | `part-00000-bd7b5d85-e1bd-440b-8817-95ec234884f3-c000.gz.parquet` | 1,125,488,657 B | `88eb6cd6e2803e153da19cbc40a498ee8e30c7adca24c7e2e75b5ffc747deb37` | CC0-1.0 |
| Security | [Mozilla Bugzilla REST API](https://wiki.mozilla.org/BMO/REST), fetched by `scripts/fetch_bugzilla.py` | snapshot taken 2026-12-04 | `mozilla_sec_bugs.jsonl` (375 bugs, 9,085 public comments) | 6,459,621 B | `5e8deddeec2dde0ae3ddc0e70e1c0aee4b527d3c4ed9564a68f589ed603d7923` | Public bug data; check Mozilla's terms before redistributing |
| Consumer | [SunidhiSriram/twcs](https://huggingface.co/datasets/SunidhiSriram/twcs), a copy of Kaggle's [Customer Support on Twitter](https://www.kaggle.com/datasets/thoughtvector/customer-support-on-twitter) | `b03fa0a7d338f210f7bae9ff9fdbe0f36d62a8b4` | `twcs.csv` | 516,508,641 B | `cd297fcfa1bf6f99938be242e8e578980bc6d1b96adc8691abec9a39175b03c0` | The copy states none. I believe the Kaggle original is CC BY-NC-SA 4.0, but I have not verified it |
| Search model | [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) | `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` | `onnx/model.onnx`, `tokenizer.json` | 133,093,490 B (model) | `828e1496…` (prefix) | MIT |
| Search model (robustness) | [BAAI/bge-base-en-v1.5](https://huggingface.co/BAAI/bge-base-en-v1.5) | `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a` | `onnx/model.onnx`, `tokenizer.json` | 435,811,539 B (model) | `9bc579acdba21c253c62a9bf866891355a63ffa3442b52c8a37d75b2ccb91848` (model), `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66` (tokenizer) | MIT |
| Enterprise (composite): permissions | [UCI Amazon Access Samples](https://archive.ics.uci.edu/dataset/216) (DOI 10.24432/C5JW2K) | UCI static download, archive dated 2023-05-22 | `amazon_access_samples.zip`, unpacked to `amzn-anon-access-samples-2.0.csv` and `amzn-anon-access-samples-history-2.0.csv` | 12,268,663 B (zip) | `d493e3378508b7f3141253c421c2267923fd8ca60ea4088afe72b21b8228d224` (zip) | CC BY 4.0 |
| Enterprise (composite): documents | [SJChen02/EnterpriseRAG-Bench](https://huggingface.co/datasets/SJChen02/EnterpriseRAG-Bench) (Onyx) | `667ae03b9278afc2d4be7ff6ea543cc562114e0d` | `data/documents/test.parquet`, `data/questions/test.parquet` | 1,409,893,131 B, 408,737 B | `6b0747bf160af9427b12101537d53056ac592ada9831c1a98ae01fa50a8d2a9f`, `e25066f4eff3843dd0f3df0d1348113471e072e75007ffe390a0aa83f2a80af2` | MIT |

Mozilla's bug data keeps changing: comments get added and access lists get edited. A fresh fetch will therefore differ from the snapshot above. Use `fetch_bugzilla.py` with the query it documents, and compare counts rather than bytes. People in that snapshot are stored only as salted hashes.

## Download

```bash
mkdir -p data/coldcases data/twcs data/bugzilla data/enron
```

```bash
curl -L -o data/coldcases/part-00000-bd7b5d85-e1bd-440b-8817-95ec234884f3-c000.gz.parquet https://huggingface.co/datasets/harvard-lil/cold-cases/resolve/5d8d0d8457ef63b6463af9737da21d3badd924ad/part-00000-bd7b5d85-e1bd-440b-8817-95ec234884f3-c000.gz.parquet
```

```bash
curl -L -o data/twcs/twcs.csv https://huggingface.co/datasets/SunidhiSriram/twcs/resolve/b03fa0a7d338f210f7bae9ff9fdbe0f36d62a8b4/twcs.csv
```

```bash
uv run python -I scripts/fetch_bugzilla.py data/bugzilla/mozilla_sec_bugs.jsonl
```

```bash
shasum -a 256 data/coldcases/*.parquet data/twcs/twcs.csv
```

For the robustness experiment, the second search model:

```bash
mkdir -p models/bge-base-en-v1.5/onnx && for f in config.json tokenizer.json onnx/model.onnx; do curl -L -o models/bge-base-en-v1.5/$f https://huggingface.co/BAAI/bge-base-en-v1.5/resolve/a5beb1e3e68b9ab74eb54cfd186867f64f240e1a/$f; done
```

For the enterprise composite (docs/composite.md). The Amazon archive unpacks to about 4.8 GB:

```bash
mkdir -p data/amazon data/erb/data/documents data/erb/data/questions
```

```bash
curl -L -o data/amazon/amazon_access_samples.zip https://archive.ics.uci.edu/static/public/216/amazon+access+samples.zip && cd data/amazon && unzip amazon_access_samples.zip && tar -xzf amzn-anon-access-samples.tgz && cd ../..
```

```bash
for f in documents questions; do curl -L -o data/erb/data/$f/test.parquet https://huggingface.co/datasets/SJChen02/EnterpriseRAG-Bench/resolve/667ae03b9278afc2d4be7ff6ea543cc562114e0d/data/$f/test.parquet; done
```

## How permissions are built (what is real, what is assumed)

**Legal (COLD Cases).**
- Real:
  - court decision text;
  - which attorneys appeared on each case, taken from the court's attorney line by a high-precision name parser (`attorney_names`);
  - the court.
- Assumed:
  - each case is a firm matter, and only its attorneys of record may read it (an ethical-wall rule);
  - a "per thread" design merges every case from one court into one document, standing in for a shared precedent folder.
- What this setup isn't: these are public opinions, not private firm files. Opposing counsel appear on the same matter team.
- Permission changes are simulated: 10% of multi-attorney rows lose one attorney after indexing, standing in for staffing changes.

**Security (Mozilla).**
- Real:
  - bug text and comments;
  - the reporter, assignee and CC history, replayed to two dates. Mozilla's [security bug policy](https://www.mozilla.org/en-US/about/governance/policies/security-group/bugs/) says people on a security bug's CC list may see it, along with the reporter and group members.
- Rows are comments written before the index date, 2024-07-01. Real access on that date is the security group, reporter, assignee, CC list, plus anyone who had already commented.
- `readers_now` is real access on the recheck date, 2024-08-01.
- Assumed: the bugs were still restricted on both dates. The anonymous API hides group changes, so the date each bug went public isn't known.
- A "per thread" design merges each product component into one document.

**Consumer (Twitter support).**
- Real:
  - customer tweets and brand replies;
  - conversations, rebuilt by following reply links;
  - brand and customer IDs (anonymized by the dataset).
- Assumed: a conversation may be read by its customer and by that brand's support agents (`agent:<brand>`).
- Kept: conversations with one customer, one brand and at least 4 tweets, from the 8 brands with the most such conversations, 60 conversations each.
- Questions are real customers' opening tweets. "Own" questions are asked by their author. "Other" questions are another customer's opening tweet asked by someone not in that conversation. Agents also ask questions about other brands' customers.
- A "per thread" design merges each brand into one document, standing in for a brand knowledge base built from past tickets.

## Reproduce

```bash
uv run python -I scripts/prepare_fields.py data out 0
```

```bash
RPCHECK_MODEL_DIR=/path/to/bge-small-en-v1.5 uv run rpcheck sweep out/legal.jsonl --questions out/legal_questions.jsonl
```

Run the same command for `security` and `consumer`.

**Messy permissions** (docs/permissions.md) are added by `scripts/make_messy.py` for a single run, or by the robustness experiment for every seed. They are modeled, not observed: nested team groups, deny walls, firm-wide shares, guests and a deleted group, laid over the real text and the real readers above.

**Robustness experiment** (docs/robustness.md):

```bash
uv run python -I scripts/robustness.py prepare data work --seeds 10 --extra-seeds 5
```

```bash
uv run python -I scripts/robustness.py run work legal bge-small --model-dir models/bge-small-en-v1.5 --extra
```

Repeat `run` for each field (`legal`, `security`, `consumer`) and model (`bge-small`, `bge-base` with its folder, `keyword` with no folder), then:

```bash
uv run python -I scripts/robustness.py analyze work report.md
```

**Enterprise composite** (docs/composite.md):

```bash
uv run python -I scripts/build_composite.py data/amazon data/erb out 0 2010-01-01 3000
```

```bash
uv run rpcheck sweep out/composite.jsonl --groups out/composite_groups.json --questions out/composite_questions.jsonl --model-dir models/bge-small-en-v1.5
```

The Enron pilot is reproduced with `scripts/enron_pilot.py` (see the README).
