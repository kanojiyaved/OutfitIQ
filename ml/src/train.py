"""
train.py — Train the content-based recommendation model.

Pipeline:
  1. Load product data from MongoDB
  2. Build TF-IDF matrix on style tags + name tokens
  3. Compute product embeddings
  4. Save model + embeddings to disk

Run:
    python ml/src/train.py
"""

import os
import pickle
import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from pymongo import MongoClient
from datetime import datetime


MONGO_URI  = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME    = "smart_outfit"
COLLECTION = "products"
MODEL_DIR  = "ml/models"
os.makedirs(MODEL_DIR, exist_ok=True)


def load_products() -> list:
    """Load all products from MongoDB."""
    client = MongoClient(MONGO_URI)
    db     = client[DB_NAME]
    products = list(db[COLLECTION].find({}, {
        "_id": 1, "name": 1, "brand": 1, "category": 1,
        "style_tags": 1, "occasions": 1, "colors": 1,
    }))
    client.close()
    print(f"Loaded {len(products)} products from DB")
    return products


def build_document(product: dict) -> str:
    """Concatenate product features into a single text document."""
    parts = []
    parts.append(product.get("name", ""))
    parts.append(product.get("brand", ""))
    parts.append(product.get("category", ""))
    parts.extend(product.get("style_tags", []))
    parts.extend(product.get("occasions", []))
    parts.extend(product.get("colors", []))
    return " ".join(p.lower() for p in parts if p)


def train_tfidf(documents: list[str]) -> TfidfVectorizer:
    """Fit TF-IDF vectorizer."""
    tfidf = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=5000,
        sublinear_tf=True,
        min_df=2,
    )
    tfidf.fit(documents)
    return tfidf


def compute_embeddings(
    tfidf: TfidfVectorizer, documents: list[str]
) -> np.ndarray:
    """Transform documents to normalized embedding matrix."""
    matrix = tfidf.transform(documents).toarray()
    return normalize(matrix)


def save_artifacts(
    tfidf: TfidfVectorizer,
    embeddings: np.ndarray,
    product_ids: list,
) -> None:
    model_path = os.path.join(MODEL_DIR, "content_filter.pkl")
    emb_path   = os.path.join(MODEL_DIR, "embeddings.npy")
    ids_path   = os.path.join(MODEL_DIR, "product_ids.json")

    with open(model_path, "wb") as f:
        pickle.dump(tfidf, f)

    np.save(emb_path, embeddings)

    with open(ids_path, "w") as f:
        json.dump(product_ids, f)

    print(f"Saved model  → {model_path}")
    print(f"Saved embeds → {emb_path} ({embeddings.shape})")
    print(f"Saved IDs    → {ids_path}")


def write_embeddings_to_db(
    product_ids: list,
    embeddings: np.ndarray,
) -> None:
    """Store each product's embedding back into MongoDB for fast serving."""
    client = MongoClient(MONGO_URI)
    db     = client[DB_NAME]
    col    = db[COLLECTION]

    bulk = []
    for pid, emb in zip(product_ids, embeddings):
        bulk.append({
            "filter": {"_id": pid},
            "update": {"$set": {"embedding": emb.tolist()}},
        })

    # Batch upsert
    for op in bulk:
        col.update_one(op["filter"], op["update"])

    client.close()
    print(f"Written {len(bulk)} embeddings to MongoDB")


def main():
    print(f"\n{'='*50}")
    print(f"  Smart Outfit — Model Training  ({datetime.now():%Y-%m-%d %H:%M})")
    print(f"{'='*50}\n")

    products = load_products()
    if not products:
        print("No products found. Run the scraper first.")
        return

    documents   = [build_document(p) for p in products]
    product_ids = [str(p["_id"]) for p in products]

    print("Fitting TF-IDF...")
    tfidf = train_tfidf(documents)

    print("Computing embeddings...")
    embeddings = compute_embeddings(tfidf, documents)

    save_artifacts(tfidf, embeddings, product_ids)

    print("Writing embeddings back to DB...")
    write_embeddings_to_db(product_ids, embeddings)

    print("\nTraining complete.")


if __name__ == "__main__":
    main()
