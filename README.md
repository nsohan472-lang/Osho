# Osho RAG

Ask questions about Osho's talks and books and get answers grounded in, and cited from, the source texts.

**Pipeline:** text/PDF files → chunking → local embeddings (sentence-transformers) → ChromaDB → top-k passages → Claude (`claude-opus-5-5`) answers with citations.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # add ANTHROPIC_API_KEY (or run `ant auth login`)
```

## Usage

1. Download the licensed sources: `osho-rag fetch`
2. Build the index: `osho-rag ingest`
3. Ask: `osho-rag ask "What does Osho say about meditation and awareness?"`

## Website

`osho-rag serve` runs the site at http://127.0.0.1:8000: the "Ask Osho" page (a scrolling story with a live demo, then answers streamed with their sources). With `OPENAI_API_KEY` set, answers are read by an original AI narrator (OpenAI `gpt-4o-mini-tts`, voice `onyx`, calm and slow delivery). You can change it with `OSHO_RAG_TTS_VOICE`. Without the key, the browser's own voice is used. Speaking a question uses the browser's speech recognition. You can speak a question (Chrome, Edge or Safari) and have the answer read aloud in a slow, calm AI voice. It is not Osho's voice, and the page says so.

`POST /api/ask` is limited to questions of 500 characters or fewer and 10 requests per IP per minute.

## Deploy on Railway

1. On railway.com, create a project with **Deploy from GitHub repo** and pick this repo. Railway finds `railway.json` and builds the `Dockerfile`. The build downloads the Wikiquote quotes and builds the index, so no volume is needed.
2. Under the service's **Variables**, add `ANTHROPIC_API_KEY`, and `OPENAI_API_KEY` for the narrator voice. Without the OpenAI key, the site uses the browser's voice.
3. Under **Settings → Networking**, click **Generate Domain**. Every push to `main` then redeploys.

## Corpus policy

Only openly licensed material may enter the index. The allowlist in `src/osho_rag/licenses.py` permits public-domain, CC0, CC BY, CC BY-SA, and works used with explicit written permission. `fetch` and `ingest` both enforce it: a file with no allowed `license:` in its front matter is skipped.

**Current sources:** [Wikiquote: Rajneesh](https://en.wikiquote.org/wiki/Rajneesh), CC BY-SA 4.0, about 60 attributed quotes. Answers print the source and the attribution that the licence requires.

**Excluded:** Osho's books and talks are copyrighted, with rights held by Osho International Foundation. archive.org bulk uploads, osho.com texts, YouTube transcripts and quote-aggregator sites carry no open licence, so they are not used.

**To add a source:** verify its licence, add an entry to `sources/manifest.json` (adapter `wikiquote` or `url`, plus `license`, `attribution`, `verified_by` and `verified_on`), then run `osho-rag fetch && osho-rag ingest`. For a file added by hand to `data/raw/`, put a front-matter header with `license:`, `title:`, `url:` and `attribution:` at the top.

## Layout

| Path | Purpose |
|---|---|
| `sources/manifest.json` | Licence-verified source list |
| `src/osho_rag/fetch.py`, `wikiquote.py` | Download and parse sources |
| `src/osho_rag/licenses.py` | Licence allowlist and front-matter helpers |
| `src/osho_rag/ingest.py` | Load and chunk source files, upsert into the vector store |
| `src/osho_rag/retrieve.py` | Semantic search for relevant passages |
| `src/osho_rag/generate.py` | Grounded answer generation with Claude |
| `src/osho_rag/cli.py` | `ingest` / `ask` commands |

## Roadmap

- [x] Licensed corpus pipeline (Wikiquote)
- [ ] More openly licensed sources, or permission from OIF
- [ ] Hybrid search (BM25 + embeddings) and reranking
- [ ] Web UI / API
- [ ] Evaluation set of question/answer pairs
