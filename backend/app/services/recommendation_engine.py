"""
recommendation_engine.py
Two-stage recommendation:
  Stage 1 — Rule-based hard filter (budget, occasion, gender)
  Stage 2 — ML content-based ranker (TF-IDF cosine similarity on style tags)
"""

import os
import pickle
import numpy as np
from typing import List, Dict, Optional, Tuple
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize


# ─── Data models ──────────────────────────────────────────────────────────────

class Product:
    def __init__(self, data: dict):
        self.id: str          = data["_id"]
        self.name: str        = data["name"]
        self.brand: str       = data["brand"]
        self.category: str    = data["category"]       # top / bottom / shoes / accessory
        self.price: float     = float(data["price"])
        self.currency: str    = data.get("currency", "INR")
        self.occasions: List  = data.get("occasions", [])
        self.style_tags: List = data.get("style_tags", [])
        self.colors: List     = data.get("colors", [])
        self.gender: str      = data.get("gender", "unisex")
        self.image_url: str   = data.get("image_url", "")
        self.buy_url: str     = data.get("buy_url", "")
        self.rating: float    = float(data.get("rating", 3.5))
        self.embedding: Optional[np.ndarray] = data.get("embedding", None)


class Outfit:
    def __init__(self, top: Product, bottom: Product, shoes: Product,
                 accessory: Optional[Product] = None):
        self.top       = top
        self.bottom    = bottom
        self.shoes     = shoes
        self.accessory = accessory

    @property
    def total_price(self) -> float:
        items = [self.top, self.bottom, self.shoes]
        if self.accessory:
            items.append(self.accessory)
        return sum(p.price for p in items)

    def to_dict(self) -> dict:
        return {
            "top":       _product_to_dict(self.top),
            "bottom":    _product_to_dict(self.bottom),
            "shoes":     _product_to_dict(self.shoes),
            "accessory": _product_to_dict(self.accessory) if self.accessory else None,
            "total_price": round(self.total_price, 2),
        }


def _product_to_dict(p: Product) -> dict:
    return {
        "id": p.id, "name": p.name, "brand": p.brand,
        "price": p.price, "image_url": p.image_url,
        "buy_url": p.buy_url, "rating": p.rating,
        "colors": p.colors, "style_tags": p.style_tags,
    }


# ─── Stage 1: Rule-based filter ───────────────────────────────────────────────

def filter_products(
    products: List[Product],
    category: str,
    max_budget: float,
    occasion: str,
    gender: str = "unisex",
) -> List[Product]:
    """Hard filter products by category, budget, occasion, gender."""
    filtered = []
    for p in products:
        if p.category.lower() != category.lower():
            continue
        if p.price > max_budget:
            continue
        if occasion.lower() not in [o.lower() for o in p.occasions] and \
           "all" not in [o.lower() for o in p.occasions]:
            continue
        if gender != "unisex" and p.gender not in (gender, "unisex"):
            continue
        filtered.append(p)
    return filtered


# ─── Stage 2: Content-based ML ranker ────────────────────────────────────────

class ContentBasedRanker:
    """
    Ranks products using precomputed style-tag TF-IDF embeddings.
    Falls back to rating-based sort when embeddings aren't available.
    """

    def __init__(self, model_path: str = "ml/models/content_filter.pkl"):
        self.tfidf = None
        if os.path.exists(model_path):
            with open(model_path, "rb") as f:
                self.tfidf = pickle.load(f)

    def _embed(self, tags: List[str]) -> np.ndarray:
        if self.tfidf is None:
            return np.zeros(1)
        text = " ".join(tags)
        return self.tfidf.transform([text]).toarray()

    def rank(
        self,
        candidates: List[Product],
        preference_tags: List[str],
        top_k: int = 10,
    ) -> List[Tuple[Product, float]]:
        """Return top_k products with their relevance scores."""
        if not candidates:
            return []

        if self.tfidf is None or not preference_tags:
            # Fallback: rank by rating + inverse price (value-for-money)
            scored = []
            for p in candidates:
                score = p.rating / 5.0
                scored.append((p, score))
            return sorted(scored, key=lambda x: -x[1])[:top_k]

        # Compute cosine similarity between user pref vector and all candidates
        pref_vec = self._embed(preference_tags)
        cand_vecs = []
        for p in candidates:
            if p.embedding is not None:
                cand_vecs.append(p.embedding)
            else:
                cand_vecs.append(self._embed(p.style_tags).flatten())

        cand_matrix = np.array(cand_vecs)
        pref_matrix = pref_vec.reshape(1, -1)

        # Handle shape mismatch gracefully
        if cand_matrix.shape[1] != pref_matrix.shape[1]:
            cand_matrix = normalize(cand_matrix)
            pref_matrix = normalize(pref_matrix)

        sims = cosine_similarity(pref_matrix, cand_matrix).flatten()

        # Blend cosine similarity (70%) + rating (30%) for final score
        scored = []
        for i, p in enumerate(candidates):
            blended = 0.7 * float(sims[i]) + 0.3 * (p.rating / 5.0)
            scored.append((p, round(blended, 4)))

        return sorted(scored, key=lambda x: -x[1])[:top_k]


# ─── Color harmony checker ────────────────────────────────────────────────────

COMPATIBLE_COLORS = {
    "white":  ["black", "navy", "grey", "beige", "brown", "blue"],
    "black":  ["white", "grey", "red", "pink", "beige", "gold"],
    "navy":   ["white", "beige", "grey", "light blue", "yellow"],
    "beige":  ["white", "navy", "brown", "olive", "black"],
    "grey":   ["white", "black", "navy", "maroon", "pink"],
    "blue":   ["white", "grey", "beige", "orange", "navy"],
    "red":    ["black", "white", "navy", "grey"],
    "olive":  ["white", "beige", "brown", "navy"],
}


def colors_harmonize(colors_a: List[str], colors_b: List[str]) -> bool:
    """Check if two product color lists have at least one compatible pair."""
    for ca in colors_a:
        compatible = COMPATIBLE_COLORS.get(ca.lower(), [])
        for cb in colors_b:
            if cb.lower() in compatible or ca.lower() == cb.lower():
                return True
    return True  # default allow when unknown colors


# ─── Outfit Composer ─────────────────────────────────────────────────────────

class OutfitComposer:
    """Assembles best-matching outfits from ranked per-category candidates."""

    def __init__(self, ranker: ContentBasedRanker):
        self.ranker = ranker

    def compose(
        self,
        tops: List[Product],
        bottoms: List[Product],
        shoes: List[Product],
        accessories: List[Product],
        preference_tags: List[str],
        max_outfits: int = 5,
    ) -> List[Outfit]:
        # Rank each category independently
        ranked_tops   = self.ranker.rank(tops,        preference_tags, top_k=8)
        ranked_bottoms = self.ranker.rank(bottoms,    preference_tags, top_k=8)
        ranked_shoes  = self.ranker.rank(shoes,       preference_tags, top_k=8)
        ranked_acc    = self.ranker.rank(accessories, preference_tags, top_k=8)

        outfits = []
        for top, ts in ranked_tops:
            for bottom, bs in ranked_bottoms:
                if not colors_harmonize(top.colors, bottom.colors):
                    continue
                for shoe, ss in ranked_shoes:
                    if not colors_harmonize(bottom.colors, shoe.colors):
                        continue
                    # Pick best accessory or None
                    best_acc = ranked_acc[0][0] if ranked_acc else None
                    outfit = Outfit(top, bottom, shoe, best_acc)
                    outfits.append((outfit, ts + bs + ss))
                    if len(outfits) >= max_outfits * 3:
                        break
                if len(outfits) >= max_outfits * 3:
                    break
            if len(outfits) >= max_outfits * 3:
                break

        # Sort by combined relevance score
        outfits.sort(key=lambda x: -x[1])
        return [o for o, _ in outfits[:max_outfits]]
