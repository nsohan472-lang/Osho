"""Load .txt / .md / .pdf files from data/raw, chunk them and index them."""
import hashlib
from pathlib import Path

from pypdf import PdfReader

from . import config
from .chunking import chunk_text, split_quotes
from .licenses import is_allowed, parse_front_matter
from . import store


def read_file(path: Path) -> tuple[dict, str]:
    """Return (licence metadata, text). PDFs carry metadata in a sibling `.meta` file."""
    if path.suffix.lower() == ".pdf":
        meta_file = path.with_name(path.name + ".meta")
        meta = parse_front_matter(meta_file.read_text())[0] if meta_file.exists() else {}
        return meta, "\n\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return parse_front_matter(path.read_text(encoding="utf-8", errors="ignore"))


def ingest(raw_dir: Path = config.RAW_DIR) -> int:
    collection = store.get_collection()
    files = [p for p in sorted(raw_dir.rglob("*")) if p.suffix.lower() in {".txt", ".md", ".pdf"}]
    total = 0
    for path in files:
        source = str(path.relative_to(raw_dir))
        meta, text = read_file(path)
        if not is_allowed(meta.get("license")):
            print(f"SKIP {source}: no allowed licence in front matter (got {meta.get('license')!r})")
            continue
        if meta.get("kind") == "quote":
            pairs = split_quotes(text)
            chunks = [q for q, _ in pairs]
            cited = [src for _, src in pairs]
        else:
            chunks = chunk_text(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
            cited = [""] * len(chunks)
        if not chunks:
            continue
        ids = [hashlib.sha1(f"{source}:{i}".encode()).hexdigest() for i in range(len(chunks))]
        base = {"source": source, "title": meta.get("title", ""), "url": meta.get("url", ""),
                "license": meta["license"], "attribution": meta.get("attribution", "")}
        metas = [{**base, "chunk": i, "cited_work": cited[i]} for i in range(len(chunks))]
        collection.upsert(ids=ids, documents=chunks, metadatas=metas)
        total += len(chunks)
        print(f"indexed {source}: {len(chunks)} chunks")
    return total
