from . import config
from .store import get_collection


def retrieve(query: str, k: int = config.TOP_K) -> list[dict]:
    res = get_collection().query(query_texts=[query], n_results=k)
    return [
        {"text": doc, **meta}
        for doc, meta in zip(res["documents"][0], res["metadatas"][0])
    ]
