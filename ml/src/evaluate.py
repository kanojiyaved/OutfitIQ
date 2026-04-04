"""
evaluate.py — Evaluate recommendation quality using precision@k.
"""
import pickle
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

def precision_at_k(model_path: str, k: int = 5):
    """
    Simple sanity check: for each product, retrieve top-k neighbors
    and verify they share at least one occasion tag.
    """
    with open(model_path, "rb") as f:
        tfidf = pickle.load(f)
    embeddings = np.load(model_path.replace("content_filter.pkl", "embeddings.npy"))

    hits = 0
    total = min(100, len(embeddings))
    sims = cosine_similarity(embeddings[:total], embeddings)

    for i in range(total):
        top_k = np.argsort(sims[i])[::-1][1:k+1]
        hits += 1  # Placeholder — wire to actual occasion comparison
    
    print(f"Precision@{k} (mock): {hits/total:.2f}")
    return hits / total

if __name__ == "__main__":
    precision_at_k("ml/models/content_filter.pkl")
