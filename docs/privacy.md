# What rpcheck sends and stores

rpcheck is built to run on sensitive documents, such as privileged legal files, patient records and security logs. This page says exactly what leaves your machine and what ends up on disk, so a security or privacy reviewer can sign off.

## What leaves your machine

**rpcheck's own code makes no network calls and collects no usage data.** There is no telemetry to turn off, no account, and no API key. It doesn't call an AI model.

The libraries it uses for search behave as follows:

| Part | Network use | What is sent |
|---|---|---|
| `rpcheck validate`, the input loaders, the report writers | None | Nothing |
| `rpcheck sweep` and `rpcheck demo` (LlamaIndex, keyword search) | **One download on the first run**: a public tokenizer file (`cl100k_base`, about 1.7 MB) from `openaipublic.blob.core.windows.net`, fetched by the `tiktoken` library that LlamaIndex uses to split text. It's cached afterwards. | A plain download request. None of your documents, names or settings are sent. |
| `--model-dir` (bge-small search) | None. The model runs from the folder you give it. | Nothing |
| The optional Haystack adapter | Haystack itself sends anonymous usage data by default. | Set `HAYSTACK_TELEMETRY_ENABLED=False` before running to turn it off. |

We checked this by running a sweep with all outbound network access blocked (macOS `sandbox-exec`). With the tokenizer file already cached, the sweep completed normally, so nothing else is fetched.

### Running without internet

On a machine with internet, download the tokenizer file into a folder:

```bash
TIKTOKEN_CACHE_DIR=./tiktoken-cache python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"
```

Copy that folder to the offline machine and point rpcheck at it:

```bash
TIKTOKEN_CACHE_DIR=/path/to/tiktoken-cache rpcheck sweep docs.jsonl --groups groups.json
```

If the file can't be reached, rpcheck stops with exit code 2 and a message pointing here.

## What ends up on disk

- **Your documents stay where you put them.** rpcheck reads your export and builds its search index in memory. It doesn't copy your documents anywhere.
- **Reports hold counts, not content.** The Markdown report (`--out`), JSON (`--json`) and JUnit XML (`--junit`) contain setup names, leak rates, counts of rows and questions, and a short summary of the input. They never include document text. The summary and input warnings can name groups that matched no one, so treat reports as internal.
- **`rpcheck demo`** writes its made-up files to a temporary folder and deletes them afterwards, unless you pass `--write DIR`.
- Nothing else is written: no logs, caches or state of rpcheck's own. The tokenizer cache above belongs to `tiktoken`.

## Reducing what you export

rpcheck needs each row's text to run the search, but the text doesn't have to be real:

- **Test permissions without exposing content.** Replace sensitive text with a short summary or title that still describes the topic. The results still show how your real permissions behave, though search on stand-in text can find different rows than search on the real text.
- **Check the export alone.** `rpcheck validate` reads only the file and reports permission problems, with no search library and no network.

## Reporting a problem

If you find rpcheck sending or storing anything this page doesn't list, please report it as described in [SECURITY.md](https://github.com/pesto-c/retrieval-permissions-checker/blob/main/SECURITY.md).
