from fastapi.testclient import TestClient

from osho_rag import web

client = TestClient(web.app)


def test_healthz():
    assert client.get("/healthz").json() == {"ok": True}


def test_index_served():
    r = client.get("/")
    assert r.status_code == 200 and "Osho" in r.text


def test_question_too_long_rejected():
    assert client.post("/api/ask", json={"question": "x" * 501}).status_code == 422


def test_ask_streams_tokens_and_sources(monkeypatch):
    passages = [{"text": "Be.", "source": "a.md", "title": "T", "url": "u", "license": "CC-BY-SA-4.0",
                 "attribution": "Wikiquote", "cited_work": "Book"}]
    monkeypatch.setattr(web, "retrieve", lambda q: passages)
    monkeypatch.setattr(web, "stream_answer", lambda q, p: iter(["Hello ", "there [1]."]))
    web._hits.clear()
    body = client.post("/api/ask", json={"question": "What is love?"}).text
    assert "event: token" in body and "event: sources" in body and '"work": "Book"' in body


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(web, "retrieve", lambda q: [])
    web._hits.clear()
    codes = [client.post("/api/ask", json={"question": "hi there"}).status_code for _ in range(web.RATE_LIMIT + 1)]
    assert codes[-1] == 429 and codes[0] == 200


def test_speak_disabled_without_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert client.get("/api/voice").json() == {"server_voice": False}
    assert client.post("/api/speak", json={"text": "Hello"}).status_code == 503


def test_speak_returns_audio(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr(web.voice, "synthesize", lambda text: b"ID3fake")
    web._hits.clear()
    r = client.post("/api/speak", json={"text": "Be still [1]."})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/mpeg" and r.content == b"ID3fake"


def test_for_speech_strips_markup():
    assert web.voice.for_speech("**Be** still [1].") == "Be still."
