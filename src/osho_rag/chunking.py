def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks, preferring paragraph boundaries."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    text = text.strip()
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = text.rfind("\n\n", start + size // 2, end)
            if cut == -1:
                cut = text.rfind(". ", start + size // 2, end)
            if cut != -1:
                end = cut + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = end - overlap
    return chunks


def split_quotes(body: str) -> list[tuple[str, str]]:
    """Split a quote file (blank-line separated, optional `(Source: ...)` line) into (quote, source)."""
    out = []
    for block in body.split("\n\n"):
        block = block.strip()
        if not block or block.startswith("#"):
            continue
        source = ""
        lines = block.splitlines()
        if len(lines) > 1 and lines[-1].startswith("(Source:") and lines[-1].endswith(")"):
            source = lines[-1][len("(Source:"):-1].strip()
            block = "\n".join(lines[:-1]).strip()
        out.append((block, source))
    return out
