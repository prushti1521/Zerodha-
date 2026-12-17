"""Opt-in local neural embeddings; no model downloads during API requests."""
import os
from functools import lru_cache

@lru_cache(maxsize=1)
def load_model():
    path=os.getenv("FINSIGHT_EMBEDDING_MODEL_PATH")
    if not path:
        return None
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(path,local_files_only=True)

def similarities(question,documents):
    model=load_model()
    if model is None:
        return None
    vectors=model.encode([question,*documents],normalize_embeddings=True)
    return vectors[1:] @ vectors[0]
