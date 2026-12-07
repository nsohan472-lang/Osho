import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(os.getenv("OSHO_RAG_ROOT") or Path(__file__).resolve().parents[2])
RAW_DIR = Path(os.getenv("OSHO_RAG_RAW_DIR", ROOT / "data" / "raw"))
INDEX_DIR = Path(os.getenv("OSHO_RAG_INDEX_DIR", ROOT / "data" / "index"))
COLLECTION = "osho"

MODEL = os.getenv("OSHO_RAG_MODEL", "claude-opus-5-5")
EMBED_MODEL = os.getenv("OSHO_RAG_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

CHUNK_SIZE = 1200      # characters
CHUNK_OVERLAP = 200
TOP_K = 8  # quotes are short, so retrieve a few more
