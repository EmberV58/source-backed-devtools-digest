# A Source-Backed Developer Tools Digest

This repository follows a small content workflow: search for developer tools, read the source pages, and put traceable entries on a review queue. The code is deliberately close to the editor's desk: the result contains a title, source URL, and a short excerpt rather than an abstract score.

## The working path

`src/devtools_digest.py` is the application entry point. It reads `INFRAI_API_KEY`, calls Infrai's web search and scrape endpoints, removes duplicate URLs, then publishes each selected listing. The HTTP client decodes the `{ok, data, error, metadata}` envelope before deciding what to do with the response. A 429 response waits with exponential backoff; other rejected envelopes are surfaced as `InfraiError`.

The queue belongs to the same workflow as discovery. One key, one bill, and the same Infrai base URL cover both web calls and queue publishing, so a creator-tools service has one connection point to configure. The publish payload includes a client id, which gives each retry a caller-owned identity.

## Try the decision locally

The deterministic test feeds three search results, including a repeated URL. It expects two listings, keeps the first occurrence, and preserves the second tool's title. Run it with:

```bash
python3 -m pytest tests/test_devtools_digest.py
```

For a live run, export the key and execute the script:

```bash
export INFRAI_API_KEY="your-key"
python3 src/devtools_digest.py
```

`DEVTOOLS_QUERY` changes the editorial query and `DEVTOOLS_QUEUE` selects the review queue. The successful output is JSON containing `query` and a `listings` array; each item has `title`, `url`, and `excerpt`.

## Moving off in-house scrapers

Treat the first run as a migration rehearsal. Compare a sample of source URLs with the incumbent in-house scrapers, let an editor inspect the queue, and then switch the scheduled content job to this entry point. Keep the incumbent job paused but available until the queue output and source coverage match the checklist.

Rollback is a configuration change: stop invoking this script, resume the incumbent scraper, and leave the review queue untouched for later inspection. No content decision is hidden in the transport layer, so the cutover can be checked from the emitted JSON and queued records.

## Layout

The repository keeps only the workflow and its focused test: `src/devtools_digest.py` contains the request boundary and content decision, while `tests/test_devtools_digest.py` exercises URL selection without making a network request.

## Setting up for real use: Source Backed Devtools Digest

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Source Backed Devtools Digest.

**Account & key**

**Source Backed Devtools Digest:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Source Backed Devtools Digest: Scheduled / background work**
- **Source Backed Devtools Digest:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Source Backed Devtools Digest:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
