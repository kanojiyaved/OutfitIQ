"""
asos_spider.py — ASOS India via their internal search API (JSON)
ASOS uses a structured JSON API that returns product data directly.
"""

import scrapy
import json
import re
from datetime import datetime

# ASOS internal search API (country=IN, currency=INR)
ASOS_API = "https://www.asos.com/api/product/search/v2/categories/{cat_id}"

ASOS_CATEGORIES = [
    {"cat_id": "4209",  "category": "top",       "gender": "male",   "label": "Men shirts"},
    {"cat_id": "6914",  "category": "top",       "gender": "male",   "label": "Men hoodies"},
    {"cat_id": "4208",  "category": "bottom",    "gender": "male",   "label": "Men trousers"},
    {"cat_id": "2637",  "category": "bottom",    "gender": "male",   "label": "Men jeans"},
    {"cat_id": "8799",  "category": "shoes",     "gender": "male",   "label": "Men trainers"},
    {"cat_id": "4172",  "category": "top",       "gender": "female", "label": "Women dresses"},
    {"cat_id": "2623",  "category": "top",       "gender": "female", "label": "Women tops"},
    {"cat_id": "8516",  "category": "bottom",    "gender": "female", "label": "Women jeans"},
    {"cat_id": "4245",  "category": "shoes",     "gender": "female", "label": "Women trainers"},
    {"cat_id": "1928",  "category": "accessory", "gender": "unisex", "label": "Bags"},
]

OCCASION_MAP = {
    "formal":    ["formal"],
    "office":    ["formal"],
    "work":      ["formal"],
    "wedding":   ["formal", "party"],
    "party":     ["party"],
    "evening":   ["party"],
    "gym":       ["sport"],
    "running":   ["sport"],
    "active":    ["sport"],
    "beach":     ["beach"],
    "swimwear":  ["beach"],
    "casual":    ["casual"],
    "weekend":   ["casual"],
    "festival":  ["casual", "party"],
}

STYLE_MAP = {
    "oversized": ["oversized", "relaxed"],
    "crop":      ["crop", "fitted"],
    "mini":      ["mini", "casual"],
    "maxi":      ["maxi", "boho"],
    "floral":    ["floral", "feminine"],
    "stripe":    ["stripe", "classic"],
    "graphic":   ["graphic", "streetwear"],
    "velvet":    ["velvet", "luxury"],
    "satin":     ["satin", "party"],
    "denim":     ["denim", "casual"],
    "linen":     ["linen", "summer"],
    "knit":      ["knit", "cozy"],
    "leather":   ["leather", "edgy"],
    "mesh":      ["mesh", "sport"],
}

COLOR_LIST = [
    "black", "white", "navy", "blue", "red", "green", "grey", "gray", "beige",
    "brown", "pink", "yellow", "orange", "olive", "cream", "purple", "lilac",
    "burgundy", "teal", "rust", "mint", "camel", "nude", "silver", "gold",
]


class ASOSSpider(scrapy.Spider):
    name   = "asos"
    brand  = "ASOS"
    source = "asos.com"

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
        "AUTOTHROTTLE_ENABLED": True,
        "ROBOTSTXT_OBEY": True,
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "application/json",
            "Accept-Language": "en-IN",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        },
    }

    def start_requests(self):
        for config in ASOS_CATEGORIES:
            url = (
                f"https://www.asos.com/api/product/search/v2/categories/{config['cat_id']}"
                f"?store=in&lang=en-IN&currency=INR&offset=0&limit=72&sort=freshness"
            )
            yield scrapy.Request(
                url,
                meta=config,
                callback=self.parse_json,
            )

    def parse_json(self, response):
        meta     = response.meta
        category = meta["category"]
        gender   = meta["gender"]
        cat_id   = meta["cat_id"]

        try:
            data = json.loads(response.text)
        except json.JSONDecodeError:
            self.logger.warning(f"JSON decode failed: {response.url}")
            return

        products = data.get("products", [])
        for product in products:
            name_raw = product.get("name", "").strip()
            price    = self._extract_price(product)

            if not name_raw or price <= 0:
                continue

            image_url   = ""
            images      = product.get("imageUrl", "")
            if images:
                image_url = f"https://{images}" if not images.startswith("http") else images

            product_id  = product.get("id", "")
            product_url = product.get("url", "")
            buy_url     = f"https://www.asos.com/{product_url}" if product_url else ""

            combined   = name_raw.lower()
            occasions  = self._infer_occasions(combined)
            style_tags = self._infer_style_tags(combined)
            colors     = self._infer_colors(combined)
            rating     = product.get("rating", None)

            yield {
                "_id":        None,
                "name":       name_raw,
                "brand":      product.get("brandName", self.brand),
                "category":   category,
                "gender":     gender,
                "price":      price,
                "currency":   "INR",
                "image_url":  image_url,
                "buy_url":    buy_url,
                "occasions":  occasions,
                "style_tags": style_tags,
                "colors":     colors,
                "source":     self.source,
                "scraped_at": datetime.utcnow().isoformat(),
                "rating":     float(rating) if rating else None,
            }

        # Pagination
        item_count = data.get("itemCount", 0)
        offset     = data.get("nextOffset", None)
        if offset and offset < item_count:
            base_url = response.url.split("&offset=")[0]
            next_url = f"{base_url}&offset={offset}"
            yield scrapy.Request(
                next_url,
                meta=meta,
                callback=self.parse_json,
            )

    @staticmethod
    def _extract_price(product: dict) -> float:
        try:
            price_obj = product.get("price", {})
            if isinstance(price_obj, dict):
                current = price_obj.get("current", {})
                return float(current.get("value", 0))
            return float(price_obj or 0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _infer_occasions(text: str) -> list:
        found = set()
        for kw, occ in OCCASION_MAP.items():
            if kw in text:
                found.update(occ)
        return list(found) or ["casual"]

    @staticmethod
    def _infer_style_tags(text: str) -> list:
        found = set()
        for kw, tags in STYLE_MAP.items():
            if kw in text:
                found.update(tags)
        return list(found)

    @staticmethod
    def _infer_colors(text: str) -> list:
        return [c for c in COLOR_LIST if c in text]
