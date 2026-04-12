import os
import pickle
import numpy as np
from typing import List, Dict, Optional, Tuple

class ProductWrapper:
    """Wrapper for SQLModel Product to keep compatibility with composer logic."""
    def __init__(self, p):
        self.id = p.id
        self.name = p.name
        self.brand = p.brand
        self.category = p.category
        self.price = p.price
        self.occasions = p.occasions
        self.style_tags = p.style_tags
        self.colors = p.colors
        self.gender = p.gender
        self.image_url = p.image_url
        self.buy_url = p.buy_url
        self.rating = p.rating

class Outfit:
    def __init__(self, top: ProductWrapper, bottom: ProductWrapper, shoes: ProductWrapper,
                 accessory: Optional[ProductWrapper] = None):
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
            "top":       self._product_to_dict(self.top),
            "bottom":    self._product_to_dict(self.bottom),
            "shoes":     self._product_to_dict(self.shoes),
            "accessory": self._product_to_dict(self.accessory) if self.accessory else None,
            "total_price": round(self.total_price, 2),
        }

    def _product_to_dict(self, p: ProductWrapper) -> dict:
        return {
            "id": p.id, "name": p.name, "brand": p.brand,
            "price": p.price, "image_url": p.image_url,
            "buy_url": p.buy_url, "rating": p.rating,
            "colors": p.colors, "style_tags": p.style_tags,
        }

class ContentBasedRanker:
    """
    Handles user preference embedding generation.
    Ranking itself is now shifted to PostgreSQL (pgvector).
    """
    def __init__(self, model_path: str = "ml/models/content_filter.pkl"):
        self.tfidf = None
        if os.path.exists(model_path):
            try:
                with open(model_path, "rb") as f:
                    self.tfidf = pickle.load(f)
            except Exception:
                pass

    def embed_tags(self, tags: List[str]) -> Optional[List[float]]:
        if self.tfidf is None or not tags:
            return None
        text = " ".join(tags)
        return self.tfidf.transform([text]).toarray()[0].tolist()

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
    for ca in colors_a:
        compatible = COMPATIBLE_COLORS.get(ca.lower(), [])
        for cb in colors_b:
            if cb.lower() in compatible or ca.lower() == cb.lower():
                return True
    return True

class OutfitComposer:
    def __init__(self, ranker: ContentBasedRanker):
        self.ranker = ranker

    def compose(
        self,
        tops: List[ProductWrapper],
        bottoms: List[ProductWrapper],
        shoes: List[ProductWrapper],
        accessories: List[ProductWrapper],
        max_outfits: int = 5,
    ) -> List[Outfit]:
        outfits = []
        # Products are assumed to be pre-ranked by the database
        for top in tops[:8]:
            for bottom in bottoms[:8]:
                if not colors_harmonize(top.colors, bottom.colors):
                    continue
                for shoe in shoes[:8]:
                    if not colors_harmonize(bottom.colors, shoe.colors):
                        continue
                    best_acc = accessories[0] if accessories else None
                    outfit = Outfit(top, bottom, shoe, best_acc)
                    outfits.append(outfit)
                    if len(outfits) >= max_outfits:
                        break
                if len(outfits) >= max_outfits:
                    break
            if len(outfits) >= max_outfits:
                break
        return outfits[:max_outfits]
