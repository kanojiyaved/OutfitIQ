"""
infer.py — Fast inference utilities (used by the backend recommendation engine).
"""
import pickle
import numpy as np
from sklearn.preprocessing import normalize

_tfidf = None
_embeddings = None
_product_ids = None

def load_model(model_path="ml/models/content_filter.pkl"):
    global _tfidf, _embeddings, _product_ids
    import json
    with open(model_path, "rb") as f:
        _tfidf = pickle.load(f)
    emb_path = model_path.replace("content_filter.pkl", "embeddings.npy")
    ids_path = model_path.replace("content_filter.pkl", "product_ids.json")
    _embeddings = np.load(emb_path)
    with open(ids_path) as f:
        _product_ids = json.load(f)

def embed_query(tags: list) -> np.ndarray:
    if _tfidf is None:
        load_model()
    text = " ".join(tags)
    vec = _tfidf.transform([text]).toarray()
    return normalize(vec)
