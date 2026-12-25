# ExampleDesk · Customer Support Assistant

[![Tests](https://github.com/karampudivarun2005-arch/support-chatbot/actions/workflows/tests.yml/badge.svg)](https://github.com/karampudivarun2005-arch/support-chatbot/actions/workflows/tests.yml)

The first published [GitHub Actions run](https://github.com/karampudivarun2005-arch/support-chatbot/actions/runs/51735216129) completed successfully.

A self-contained support chatbot for a fictional SaaS company. It retrieves articles using BM25, returns traceable answers without generating invented policies, stores chat history in SQLite and visualizes per-session conversation statistics.

**Stack:** Python 3.10+, SQLite, HTTP/JSON, HTML, CSS and JavaScript. No API key, third-party package or external model is needed.

## Quick start

```bash
git clone https://github.com/karampudivarun2005-arch/support-chatbot.git
cd support-chatbot
python app.py
```

Open **http://127.0.0.1:8000** in your browser. If Python is installed as `python3`, use that command instead. Stop the server with Ctrl+C. To use a different port or database, run `python app.py --port 8080 --db demo.db`.

### Try these examples

| Question | Expected source / behavior |
|---|---|
| I forgot my password | ACC-01: Reset your password |
| How can I request a refund? | BILL-01: Refund eligibility |
| Export reports as CSV | PROD-01: Export workspace reports |
| How tall is Mount Everest? | No match; honest fallback |

The dashboard displays question count, matched percentage, unmatched count and topic distribution for your current conversation. Refresh to recover the same session; select **New chat** to begin an independent session.

## How it works

```text
 Browser Chat UI ─── POST /api/chat ──> Python HTTP handler
       |                                      |
       |                                tokenize + BM25
       |                                      |
       |<──── article answer + source ─── knowledge.json
       |                                      |
       |                            store user/assistant messages
       |                                      |
       +──── GET history/analytics ────── SQLite
```

1. Load the fictional knowledge base from JSON. Normalize words, remove common stop words and map a small set of aliases.
2. Rank articles with BM25 using inverse document frequency, term frequency and length normalization.
3. Apply a score floor; short queries with very similar top scores are treated as ambiguous. If no match qualifies, ask the user to clarify or contact support.
4. Return the original article text and ID. No LLM is used. The UI displays the source alongside the answer.
5. Save messages with a session ID in SQLite. Parameterized SQL queries retrieve history and aggregate topic counts.

This is an **article retrieval assistant** rather than a generative model, and the match rate reflects how often a source was returned, not accuracy or human satisfaction.

## API

All session-specific endpoints require the `X-Session-ID` header containing 32 hexadecimal characters. The UI generates a random ID and saves it locally in the browser.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Health status |
| POST | `/api/chat` | JSON body: `{"message":"How can I request a refund?"}` |
| GET | `/api/history` | Up to 100 messages from this session, oldest first |
| GET | `/api/analytics` | Aggregate counts and topic distribution |

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "X-Session-ID: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" \
  -d '{"message":"How can I request a refund?"}'
curl http://127.0.0.1:8000/api/analytics \
  -H "X-Session-ID: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
```

## Project structure

```text
app.py                 Local HTTP server and endpoints
chatbot.py             Search scoring and SQLite persistence
data/knowledge.json    12 fictional support articles
static/                Responsive chat and analytics dashboard
tests/                 Retrieval checks and real HTTP integration tests
.github/workflows/     CI workflow for Python tests
```

## Verification

```bash
python -m unittest discover -s tests -v
```

The suite contains 12 automated checks, including expected article matches, unknown-question handling, direct HTTP delivery of the UI, API health, invalid input, session isolation, analytics consistency and unavailable private data paths. The included GitHub Actions workflow runs the same suite when pushed.

## Limitations and next steps

- A word-based retriever can miss paraphrases and cannot infer answers absent from the provided articles. Context is stored, but each query is ranked independently.
- This demo is bound to localhost. Session IDs are not authentication, and the sample server is not hardened for production. Add proper authentication, TLS, rate limits, storage retention controls and deployment infrastructure before making it public.
- All company information is fictional. Do not send secrets or real customer data.
- To reset persisted demo data, stop the server and delete your local `chat.db`; do not commit that file.
- Future upgrades could include a pre-trained embedding-based ranker, a labelled query evaluation set and an agent hand-off integration.

## Portfolio transparency

This repo is an AI-assisted project scaffold intended for study, extension, and demonstration. Review the implementation, run it locally and be ready to explain the BM25 scoring, REST endpoints, SQL aggregation and fallback conditions before representing it as personal project work in a résumé or interview.
