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

1. Put `.txt`, `.md` or `.pdf` files in `data/raw/` (they are git-ignored; only use texts you have the right to use).
2. Build the index: `osho-rag ingest`
3. Ask: `osho-rag ask "What does Osho say about meditation and awareness?"`

## Layout

| Path | Purpose |
|---|---|
| `src/osho_rag/ingest.py` | Load and chunk source files, upsert into the vector store |
| `src/osho_rag/retrieve.py` | Semantic search for relevant passages |
| `src/osho_rag/generate.py` | Grounded answer generation with Claude |
| `src/osho_rag/cli.py` | `ingest` / `ask` commands |

## Roadmap

- [ ] Gather a source corpus
- [ ] Hybrid search (BM25 + embeddings) and reranking
- [ ] Web UI / API
- [ ] Evaluation set of question/answer pairs
