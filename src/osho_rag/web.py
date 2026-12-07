"""Website: static page + streaming /api/ask."""
import json
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import config
from .generate import source_list, stream_answer
from .retrieve import retrieve

WEB_DIR = config.ROOT / "web"
RATE_LIMIT = 10  # requests per IP per minute
_hits: dict[str, deque] = defaultdict(deque)

app = FastAPI(title="Osho RAG")


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=500)


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")


def _check_rate(ip: str) -> None:
    now = time.monotonic()
    q = _hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Slow down a little. Take a breath and ask again in a minute.")
    q.append(now)


def _sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.post("/api/ask")
def ask(body: Ask, request: Request):
    _check_rate(_client_ip(request))
    question = body.question.strip()
    passages = retrieve(question)

    def events():
        if not passages:
            yield _sse("token", "The quote index is empty.")
        else:
            try:
                for text in stream_answer(question, passages):
                    yield _sse("token", text)
            except Exception:
                yield _sse("error", "Something went wrong while answering. Please try again.")
                return
            attribution = sorted({p["attribution"] for p in passages if p.get("attribution")})
            yield _sse("sources", {"sources": source_list(passages), "attribution": attribution})
        yield _sse("done", {})

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
