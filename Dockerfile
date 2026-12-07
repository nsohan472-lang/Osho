FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface OSHO_RAG_ROOT=/app
WORKDIR /app

# CPU-only torch keeps the image small (no CUDA libraries).
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY pyproject.toml README.md ./
COPY src ./src
COPY sources ./sources
COPY web ./web
RUN pip install .

# Bake the licensed corpus, index and embedding model into the image.
RUN mkdir -p data/raw && osho-rag fetch && osho-rag ingest

EXPOSE 8000
CMD ["sh", "-c", "uvicorn osho_rag.web:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
