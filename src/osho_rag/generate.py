import anthropic

from . import config

SYSTEM = (
    "You answer questions about Osho's teachings using only the numbered passages provided. "
    "Cite passages inline like [1]. If the passages don't contain the answer, say so plainly "
    "instead of drawing on outside knowledge."
)


def build_prompt(question: str, passages: list[dict]) -> str:
    ctx = "\n\n".join(
        f"[{i}] (source: {p['source']})\n{p['text']}" for i, p in enumerate(passages, 1)
    )
    return f"<passages>\n{ctx}\n</passages>\n\nQuestion: {question}"


def answer(question: str, passages: list[dict]) -> str:
    client = anthropic.Anthropic()
    with client.beta.messages.stream(
        model=config.MODEL,
        max_tokens=64000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium"},
        system=SYSTEM,
        messages=[{"role": "user", "content": build_prompt(question, passages)}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
        msg = stream.get_final_message()
    print()
    if msg.stop_reason == "refusal":
        return "[The model declined to answer this question.]"
    return "".join(b.text for b in msg.content if b.type == "text")
