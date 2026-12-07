"""Corpus licence policy: only these licences may enter the index."""

ALLOWED = {"public-domain", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "explicit-permission"}


def is_allowed(license_id: str | None) -> bool:
    return bool(license_id) and license_id.strip() in ALLOWED


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Parse a simple `---\\nkey: value\\n---` header. Returns (meta, body)."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[end + 5:]


def render_front_matter(meta: dict) -> str:
    lines = [f"{k}: {str(v).replace(chr(10), ' ')}" for k, v in meta.items()]
    return "---\n" + "\n".join(lines) + "\n---\n"
