from pathlib import Path

from osho_rag.licenses import is_allowed, parse_front_matter, render_front_matter
from osho_rag.wikiquote import clean, parse_quotes

FIXTURE = Path(__file__).parent / "fixtures" / "wikiquote_sample.wikitext"


def test_licence_allowlist():
    assert is_allowed("CC-BY-SA-4.0")
    assert not is_allowed(None)
    assert not is_allowed("")
    assert not is_allowed("all-rights-reserved")


def test_front_matter_roundtrip():
    text = render_front_matter({"license": "CC0-1.0", "title": "X"}) + "body"
    meta, body = parse_front_matter(text)
    assert meta == {"license": "CC0-1.0", "title": "X"}
    assert body == "body"
    assert parse_front_matter("no header")[0] == {}


def test_clean_markup():
    assert clean("'''Bold''' [[Zen|zen]] text<ref>cite</ref>{{tpl|x}}") == "Bold zen text"


def test_parse_skips_quotes_about():
    quotes = parse_quotes(FIXTURE.read_text())
    assert quotes
    assert all(not q["section"].lower().startswith("quotes about") for q in quotes)
    assert any(q["source"] for q in quotes)


def test_ingest_rejects_unlicensed(tmp_path, monkeypatch):
    from osho_rag import ingest as ing

    (tmp_path / "bad.md").write_text("no licence here " * 20)
    (tmp_path / "good.md").write_text(render_front_matter({"license": "CC0-1.0"}) + "free text " * 20)
    stored = []

    class FakeCollection:
        def upsert(self, ids, documents, metadatas):
            stored.extend(m["source"] for m in metadatas)

    monkeypatch.setattr(ing.store, "get_collection", lambda: FakeCollection())
    ing.ingest(tmp_path)
    assert stored and set(stored) == {"good.md"}
