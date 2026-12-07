from . import config


def get_collection():
    import chromadb
    from chromadb.utils import embedding_functions

    client = chromadb.PersistentClient(path=str(config.INDEX_DIR))
    embed = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=config.EMBED_MODEL)
    return client.get_or_create_collection(config.COLLECTION, embedding_function=embed)
