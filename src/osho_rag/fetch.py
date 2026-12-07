"""Fetch sources listed in sources/manifest.json into data/raw, licence-checked."""
import json
import re
import urllib.parse
from pathlib import Path

import httpx

from . import config
from .licenses import is_allowed, render_front_matter
from .wikiquote import parse_quotes

MANIFEST = config.ROOT / "sources" / "manifest.json"
USER_AGENT = "osho-rag/0.1 (open-source research tool)"


def _get(url: str) -> bytes:
    r = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=60, follow_redirects=True)
    r.raise_for_status()
    return r.content


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "item"


def _wikiquote(src: dict, out: Path) -> int:
    api = f"https://{src.get('lang', 'en')}.wikiquote.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "parse", "page": src["page"], "prop": "wikitext", "format": "json", "formatversion": 2}
    )
    wikitext = json.loads(_get(api))["parse"]["wikitext"]
    quotes = parse_quotes(wikitext)
    # Group quotes by section so each file is a coherent document.
    groups: dict[str, list[dict]] = {}
    for q in quotes:
        groups.setdefault(q["section"] or "Quotes", []).append(q)
    for section, qs in groups.items():
        meta = {k: src[k] for k in ("title", "url", "license", "license_url", "attribution")}
        meta["section"] = section
        meta["kind"] = "quote"
        body = "\n\n".join(q["text"] + (f"\n(Source: {q['source']})" if q["source"] else "") for q in qs)
        (out / f"{_slug(section)}.md").write_text(render_front_matter(meta) + f"\n# {section}\n\n{body}\n", encoding="utf-8")
    return len(quotes)


def _url(src: dict, out: Path) -> int:
    data = _get(src["url"])
    suffix = ".pdf" if data[:4] == b"%PDF" else ".md"
    meta = {k: src[k] for k in ("title", "url", "license", "license_url", "attribution")}
    if suffix == ".pdf":
        (out / "document.pdf").write_bytes(data)
        (out / "document.pdf.meta").write_text(render_front_matter(meta), encoding="utf-8")
    else:
        text = re.sub(r"<[^>]+>", " ", data.decode("utf-8", "ignore"))
        (out / "document.md").write_text(render_front_matter(meta) + text, encoding="utf-8")
    return 1


ADAPTERS = {"wikiquote": _wikiquote, "url": _url}


def fetch(manifest: Path = MANIFEST, raw_dir: Path = config.RAW_DIR) -> None:
    for src in json.loads(manifest.read_text())["sources"]:
        if not is_allowed(src.get("license")):
            print(f"SKIP {src['id']}: licence {src.get('license')!r} not allowed")
            continue
        out = raw_dir / src["id"]
        out.mkdir(parents=True, exist_ok=True)
        n = ADAPTERS[src["adapter"]](src, out)
        print(f"fetched {src['id']}: {n} items -> {out}")
