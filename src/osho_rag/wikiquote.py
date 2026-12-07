"""Parse Wikiquote wikitext into attributed quotes."""
import re

# Sections whose quotes are not Osho's own words.
SKIP_SECTIONS = re.compile(r"^quotes about|disputed|misattributed|external|see also|references", re.I)


def clean(markup: str) -> str:
    s = re.sub(r"<ref[^>/]*/>", "", markup)
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    while re.search(r"\{\{[^{}]*\}\}", s):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\s+([^\]]*)\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\]", "", s)
    s = s.replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", s).strip()


PAGE_REF = re.compile(r"^(?:p|pp|page|pages)\.?\s*\d+(?:\s*[-–]\s*\d+)?\.?$", re.I)


def _resolve_source(src: str, section: str) -> str:
    """A bare page reference ("p. 10") means nothing alone: attach the section's work title."""
    if PAGE_REF.match(src):
        return f"{section}, {src}" if section and section != "Quotes" else ""
    return src


def parse_quotes(wikitext: str) -> list[dict]:
    quotes: list[dict] = []
    section = ""
    skipping = False
    for line in wikitext.splitlines():
        h = re.match(r"^(=+)\s*(.*?)\s*\1\s*$", line)
        if h:
            level = len(h.group(1))
            if level == 2:
                section = clean(h.group(2))
                skipping = bool(SKIP_SECTIONS.search(section))
            elif not skipping and level > 2:
                section = clean(h.group(2))
            continue
        if skipping:
            continue
        if re.match(r"^\*[^*:]", line):
            text = clean(line[1:])
            if len(text) > 15:
                quotes.append({"text": text, "source": "", "section": section})
        elif re.match(r"^\*\*", line) and quotes:
            src = _resolve_source(clean(line.lstrip("*")), section)
            if not src:
                continue
            quotes[-1]["source"] = (quotes[-1]["source"] + "; " + src).strip("; ")
    return quotes
