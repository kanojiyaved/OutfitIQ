import re
from datetime import datetime
from typing import Dict, Any

class CleanerPipeline:
    """
    Stage 1: Validate and clean each scraped item.
    Drops items that are missing critical fields or have invalid prices.
    """

    MIN_PRICE = 100      # INR
    MAX_PRICE = 500_000  # INR

    VALID_CATEGORIES  = {"top", "bottom", "shoes", "accessory"}
    VALID_GENDERS     = {"male", "female", "unisex"}

    def process_item(self, item, spider):
        # Required fields
        if not item.get("name") or not item.get("brand"):
            return None # Drop item

        # Normalize price
        price = item.get("price", 0)
        try:
            price = float(price)
        except (TypeError, ValueError):
            return None

        if not (self.MIN_PRICE <= price <= self.MAX_PRICE):
            return None

        # Normalize category
        cat = (item.get("category") or "").lower().strip()
        if cat not in self.VALID_CATEGORIES:
            return None

        # Normalize gender
        gender = (item.get("gender") or "unisex").lower().strip()
        if gender not in self.VALID_GENDERS:
            gender = "unisex"

        # Clean name
        name = re.sub(r"\s+", " ", item["name"].strip())

        # Ensure lists
        occasions  = item.get("occasions") or ["casual"]
        style_tags = item.get("style_tags") or []
        colors     = item.get("colors") or []

        # Assign default rating if missing
        rating = item.get("rating")
        if rating is None:
            rating = 3.5
        try:
            rating = max(1.0, min(5.0, float(rating)))
        except (TypeError, ValueError):
            rating = 3.5

        item.update({
            "name":       name,
            "category":   cat,
            "gender":     gender,
            "price":      round(price, 2),
            "occasions":  [o.lower() for o in occasions],
            "style_tags": [t.lower() for t in style_tags],
            "colors":     [c.lower() for c in colors],
            "rating":     rating,
            "updated_at": datetime.utcnow().isoformat(),
        })

        return item
