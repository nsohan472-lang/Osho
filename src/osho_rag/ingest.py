"""Load .txt / .md / .pdf files from data/raw, chunk them and index them."""
import hashlib
from pathlib import Path

from pypdf import PdfReader

from . import config
from .chunking import chunk_text
from .store import get_collection


def read_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return "\n\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def ingest(raw_dir: Path = config.RAW_DIR) -> int:
    collection = get_collection()
    files = [p for p in sorted(raw_dir.rglob("*")) if p.suffix.lower() in {".txt", ".md", ".pdf"}]
    total = 0
    for path in files:
        chunks = chunk_text(read_file(path), config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        if not chunks:
            continue
        source = str(path.relative_to(raw_dir))
        ids = [hashlib.sha1(f"{source}:{i}".encode()).hexdigest() for i in range(len(chunks))]
        metas = [{"source": source, "chunk": i} for i in range(len(chunks))]
        collection.upsert(ids=ids, documents=chunks, metadatas=metas)
        total += len(chunks)
        print(f"indexed {source}: {len(chunks)} chunks")
    return total
