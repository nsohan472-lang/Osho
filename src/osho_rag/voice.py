"""Text-to-speech with an original AI narrator voice (not an imitation of any real person)."""
import os
import re

TTS_MODEL = os.getenv("OSHO_RAG_TTS_MODEL", "gpt-4o-mini-tts")
TTS_VOICE = os.getenv("OSHO_RAG_TTS_VOICE", "onyx")
DELIVERY = (
    "Speak as a calm, warm, contemplative narrator reading quotations aloud. "
    "Low and gentle, unhurried, with soft emphasis and a natural pause after each sentence. "
    "Do not imitate any particular real person or accent."
)


def enabled() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def for_speech(text: str) -> str:
    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"[*_#>]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"\s+([.,!?;:])", r"\1", text)


def synthesize(text: str) -> bytes:
    from openai import OpenAI

    resp = OpenAI().audio.speech.create(
        model=TTS_MODEL,
        voice=TTS_VOICE,
        input=for_speech(text),
        instructions=DELIVERY,
        response_format="mp3",
        speed=0.9,
    )
    return resp.content
