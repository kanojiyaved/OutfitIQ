import os
import pickle
import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from sqlmodel import SQLModel, Field, create_engine, Session, select, Column
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector
from datetime import datetime
from typing import List, Optional

# Minimal Product model for training
class Product(SQLModel, table=True):
    id: Optional[str] = Field(default=None, primary_key=True)
    name: str
    brand: str
    category: str
    style_tags: List[str] = Field(sa_column=Column(JSONB))
    occasions: List[str] = Field(sa_column=Column(JSONB))
    colors: List[str] = Field(sa_column=Column(JSONB))
    embedding: Optional[List[float]] = Field(sa_column=Column(Vector(5000)))

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/outfitiq")
MODEL_DIR  = "ml/models"
os.makedirs(MODEL_DIR, exist_ok=True)

engine = create_engine(DATABASE_URL)

def load_products() -> list:
    """Load all products from PostgreSQL."""
    with Session(engine) as session:
        statement = select(Product)
        products = session.exec(statement).all()
        print(f"Loaded {len(products)} products from PostgreSQL")
        return [p.dict() for p in products]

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
    from sklearn.feature_extraction.text import TfidfVectorizer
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
    """Store each product's embedding back into PostgreSQL."""
    with Session(engine) as session:
        for pid, emb in zip(product_ids, embeddings):
            product = session.get(Product, pid)
            if product:
                product.embedding = emb.tolist()
        session.commit()
    print(f"Written {len(product_ids)} embeddings to PostgreSQL")

def main():
    print(f"\n{'='*50}")
    print(f"  Smart Outfit — Model Training  ({datetime.now():%Y-%m-%d %H:%M})")
    print(f"{'='*50}\n")

    products = load_products()
    if not products:
        print("No products found in PostgreSQL. Run the scraper first.")
        return

    documents   = [build_document(p) for p in products]
    product_ids = [p["id"] for p in products]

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
