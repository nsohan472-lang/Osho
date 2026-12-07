from typing import Iterator

import anthropic

from . import config

SYSTEM = (
    "You answer questions about Osho's teachings using only the numbered quotes provided.\n"
    "Be crisp: 2-4 short sentences, under 80 words, plain prose with no headings, lists or bold. "
    "Lead with the single most fitting quote in Osho's own words, then one line on what it means. "
    "Cite inline like [1]. If the quotes don't answer the question, say so in one sentence."
)


def build_prompt(question: str, passages: list[dict]) -> str:
    ctx = "\n\n".join(
        f"[{i}] (from: {p.get('cited_work') or 'unknown work'})\n{p['text']}"
        for i, p in enumerate(passages, 1)
    )
    return f"<passages>\n{ctx}\n</passages>\n\nQuestion: {question}"


REFUSAL_NOTE = "I can't answer that one from these quotes. Try asking about another part of Osho's teaching."


def stream_answer(question: str, passages: list[dict], max_tokens: int = 600) -> Iterator[str]:
    """Yield the answer text as it is generated."""
    client = anthropic.Anthropic()
    with client.beta.messages.stream(
        model=config.MODEL,
        max_tokens=max_tokens,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low"},
        system=SYSTEM,
        messages=[{"role": "user", "content": build_prompt(question, passages)}],
    ) as stream:
        yield from stream.text_stream
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        yield "\n\n" + REFUSAL_NOTE


def answer(question: str, passages: list[dict]) -> str:
    parts = []
    for text in stream_answer(question, passages):
        print(text, end="", flush=True)
        parts.append(text)
    print()
    return "".join(parts)


def source_list(passages: list[dict]) -> list[dict]:
    return [
        {
            "n": i,
            "work": p.get("cited_work") or "",
            "title": p.get("title") or p.get("source", ""),
            "url": p.get("url", ""),
            "license": p.get("license", ""),
        }
        for i, p in enumerate(passages, 1)
    ]
