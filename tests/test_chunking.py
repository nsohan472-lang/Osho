from osho_rag.chunking import chunk_text


def test_chunks_cover_text_with_overlap():
    text = "\n\n".join(f"Paragraph {i}. " + "word " * 50 for i in range(20))
    chunks = chunk_text(text, 500, 100)
    assert len(chunks) > 1
    assert all(len(c) <= 500 for c in chunks)
    assert chunks[0].startswith("Paragraph 0")
    assert "Paragraph 19" in chunks[-1]


def test_empty_text():
    assert chunk_text("   ", 500, 100) == []
