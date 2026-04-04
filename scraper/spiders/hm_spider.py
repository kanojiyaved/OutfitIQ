"""
hm_spider.py — H&M India uses a JSON API endpoint — much easier than HTML scraping.
No Playwright needed; direct JSON fetch.
"""

import scrapy
import json
import re
from datetime import datetime

# H&M exposes a structured JSON API for product listings
HM_API_BASE = "https://www2.hm.com/en_in/search-results.json"

CATEGORY_CONFIGS = [
    {
        "params": {"query": "men shirts", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "top",
        "gender": "male",
    },
    {
        "params": {"query": "men trousers", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "bottom",
        "gender": "male",
    },
    {
        "params": {"query": "women dresses", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "top",
        "gender": "female",
    },
    {
        "params": {"query": "women tops blouses", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "top",
        "gender": "female",
    },
    {
        "params": {"query": "women jeans trousers", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "bottom",
        "gender": "female",
    },
    {
        "params": {"query": "men shoes sneakers", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "shoes",
        "gender": "male",
    },
    {
        "params": {"query": "women shoes heels", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "shoes",
        "gender": "female",
    },
    {
        "params": {"query": "accessories bags belts", "page-size": 60, "page": 0, "sort": "RELEVANCE"},
        "category": "accessory",
        "gender": "unisex",
    },
]

OCCASION_KEYWORDS = {
    "suit":      ["formal"],
    "blazer":    ["formal", "party"],
    "shirt":     ["formal", "casual"],
    "tshirt":    ["casual"],
    "t-shirt":   ["casual"],
    "jeans":     ["casual"],
    "trouser":   ["formal", "casual"],
    "chino":     ["casual", "formal"],
    "short":     ["casual", "beach"],
    "dress":     ["party", "casual"],
    "jumpsuit":  ["party", "casual"],
    "swimwear":  ["beach"],
    "sport":     ["sport"],
    "sneaker":   ["casual", "sport"],
    "heel":      ["party", "formal"],
    "loafer":    ["casual", "formal"],
    "sandal":    ["casual", "beach"],
}

STYLE_KEYWORDS = {
    "oversized": ["oversized", "relaxed"],
    "slim":      ["slim", "fitted"],
    "relaxed":   ["relaxed", "comfort"],
    "regular":   ["classic"],
    "floral":    ["floral", "feminine"],
    "stripe":    ["stripe", "classic"],
    "linen":     ["linen", "summer"],
    "denim":     ["denim", "casual"],
    "knit":      ["knit", "cozy"],
    "graphic":   ["graphic", "streetwear"],
    "pleated":   ["pleated", "formal"],
}

COLOR_LIST = [
    "black", "white", "navy", "blue", "red", "green", "grey", "gray", "beige",
    "brown", "pink", "yellow", "orange", "olive", "cream", "purple", "lilac",
    "burgundy", "teal", "rust", "mint", "camel", "ecru", "denim",
]


class HMSpider(scrapy.Spider):
    name   = "hm"
    brand  = "H&M"
    source = "hm.com/in"

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
        "AUTOTHROTTLE_ENABLED": True,
        "ROBOTSTXT_OBEY": True,
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "application/json",
            "Accept-Language": "en-IN,en;q=0.9",
        },
    }

    def start_requests(self):
        for config in CATEGORY_CONFIGS:
            url = HM_API_BASE + "?" + "&".join(
                f"{k}={v}" for k, v in config["params"].items()
            )
            yield scrapy.Request(
                url,
                meta={"category": config["category"], "gender": config["gender"]},
                callback=self.parse_json,
            )

    def parse_json(self, response):
        category = response.meta["category"]
        gender   = response.meta["gender"]

        try:
            data = json.loads(response.text)
        except json.JSONDecodeError:
            self.logger.warning(f"JSON decode error for {response.url}")
            return

        products = data.get("products", [])

        for product in products:
            name_raw  = product.get("name", "").strip()
            price_val = product.get("price", {})
            price     = self._extract_price(price_val)

            if price <= 0 or not name_raw:
                continue

            image_url  = product.get("images", [{}])[0].get("url", "")
            product_id = product.get("code", "")
            buy_url    = f"https://www2.hm.com/en_in/productpage.{product_id}.html"

            name_lower = name_raw.lower()
            desc_lower = (product.get("description", "") or "").lower()
            combined   = f"{name_lower} {desc_lower}"

            occasions  = self._infer_occasions(combined)
            style_tags = self._infer_style_tags(combined)
            colors     = self._infer_colors(combined)
            rating     = product.get("averageRating", None)

            yield {
                "_id":        None,
                "name":       name_raw,
                "brand":      self.brand,
                "category":   category,
                "gender":     gender,
                "price":      price,
                "currency":   "INR",
                "image_url":  f"https:{image_url}" if image_url.startswith("//") else image_url,
                "buy_url":    buy_url,
                "occasions":  occasions,
                "style_tags": style_tags,
                "colors":     colors,
                "source":     self.source,
                "scraped_at": datetime.utcnow().isoformat(),
                "rating":     float(rating) if rating else None,
            }

        # Pagination
        pagination = data.get("pagination", {})
        current    = pagination.get("currentPage", 0)
        total_pages = pagination.get("totalPages", 1)

        if current < total_pages - 1:
            # Build next page URL
            next_url = response.url.replace(f"page={current}", f"page={current+1}")
            yield scrapy.Request(
                next_url,
                meta={"category": category, "gender": gender},
                callback=self.parse_json,
            )

    @staticmethod
    def _extract_price(price_obj: dict) -> float:
        """H&M returns price as {'value': 1999, 'currencyIso': 'INR'}"""
        if isinstance(price_obj, dict):
            v = price_obj.get("value", 0)
            return float(v) if v else 0.0
        if isinstance(price_obj, (int, float)):
            return float(price_obj)
        cleaned = re.sub(r"[^\d.]", "", str(price_obj).replace(",", ""))
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    @staticmethod
    def _infer_occasions(text: str) -> list:
        found = set()
        for kw, occ in OCCASION_KEYWORDS.items():
            if kw in text:
                found.update(occ)
        return list(found) or ["casual"]

    @staticmethod
    def _infer_style_tags(text: str) -> list:
        found = set()
        for kw, tags in STYLE_KEYWORDS.items():
            if kw in text:
                found.update(tags)
        return list(found)

    @staticmethod
    def _infer_colors(text: str) -> list:
        return [c for c in COLOR_LIST if c in text]
