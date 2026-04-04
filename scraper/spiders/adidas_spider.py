"""
adidas_spider.py — Adidas India (uses structured JSON-LD + data attributes)
"""

import scrapy
from scrapy_playwright.page import PageMethod
import json
import re
from datetime import datetime

CATEGORY_URLS = [
    ("https://www.adidas.co.in/men-shoes", "shoes", "male"),
    ("https://www.adidas.co.in/women-shoes", "shoes", "female"),
    ("https://www.adidas.co.in/men-clothing", "top", "male"),
    ("https://www.adidas.co.in/women-clothing", "top", "female"),
]

SPORT_KEYWORDS = ["running", "training", "football", "basketball", "tennis",
                   "yoga", "swim", "hiking", "golf", "cricket"]
CASUAL_KEYWORDS = ["lifestyle", "originals", "classic", "streetwear", "campus",
                   "stan smith", "superstar", "gazelle", "samba", "forum"]

COLOR_LIST = [
    "black", "white", "navy", "blue", "red", "green", "grey", "gray", "beige",
    "pink", "yellow", "orange", "olive", "cream", "purple", "silver", "gold",
]


class AdidasSpider(scrapy.Spider):
    name   = "adidas"
    brand  = "Adidas"
    source = "adidas.co.in"

    custom_settings = {
        "DOWNLOAD_HANDLERS": {
            "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
            "http":  "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
        },
        "PLAYWRIGHT_BROWSER_TYPE": "chromium",
        "PLAYWRIGHT_LAUNCH_OPTIONS": {"headless": True},
        "DOWNLOAD_DELAY": 3,
        "AUTOTHROTTLE_ENABLED": True,
        "ROBOTSTXT_OBEY": True,
    }

    def start_requests(self):
        for url, category, gender in CATEGORY_URLS:
            yield scrapy.Request(
                url,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_methods": [
                        PageMethod("wait_for_selector", "div[data-auto-id='glass-product-card']"),
                        PageMethod("evaluate", "window.scrollTo(0, document.body.scrollHeight)"),
                        PageMethod("wait_for_timeout", 2000),
                    ],
                    "category": category,
                    "gender":   gender,
                },
                callback=self.parse_listing,
            )

    async def parse_listing(self, response):
        page = response.meta.get("playwright_page")
        if page:
            await page.close()

        category = response.meta["category"]
        gender   = response.meta["gender"]

        for card in response.css("div[data-auto-id='glass-product-card']"):
            name_raw  = card.css("p[data-auto-id='glass-product-card-title']::text").get("").strip()
            subtitle  = card.css("p[data-auto-id='glass-product-card-subtitle']::text").get("").strip()
            price_str = card.css("div[data-auto-id='glass-product-card-price'] span::text").get("0")
            image_url = card.css("img::attr(src)").get("")
            link      = card.css("a::attr(href)").get("")

            price = self._clean_price(price_str)
            if price <= 0 or not name_raw:
                continue

            combined   = f"{name_raw} {subtitle}".lower()
            occasions  = self._infer_occasions(combined)
            style_tags = self._infer_style_tags(combined)
            colors     = self._infer_colors(combined)

            yield {
                "_id":        None,
                "name":       name_raw,
                "brand":      self.brand,
                "category":   category,
                "gender":     gender,
                "price":      price,
                "currency":   "INR",
                "image_url":  image_url,
                "buy_url":    f"https://www.adidas.co.in{link}" if link.startswith("/") else link,
                "occasions":  occasions,
                "style_tags": style_tags,
                "colors":     colors,
                "source":     self.source,
                "scraped_at": datetime.utcnow().isoformat(),
                "rating":     None,
            }

    @staticmethod
    def _clean_price(price_str: str) -> float:
        cleaned = re.sub(r"[^\d.]", "", price_str.replace(",", ""))
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    @staticmethod
    def _infer_occasions(text: str) -> list:
        for kw in SPORT_KEYWORDS:
            if kw in text:
                return ["sport"]
        for kw in CASUAL_KEYWORDS:
            if kw in text:
                return ["casual"]
        return ["casual", "sport"]

    @staticmethod
    def _infer_style_tags(text: str) -> list:
        tags = []
        if "originals" in text:
            tags.extend(["streetwear", "retro"])
        if "ultraboost" in text or "running" in text:
            tags.extend(["performance", "sport"])
        if "classic" in text or "stan smith" in text:
            tags.extend(["classic", "minimal"])
        if "terrex" in text:
            tags.extend(["outdoor", "utility"])
        return tags

    @staticmethod
    def _infer_colors(text: str) -> list:
        return [c for c in COLOR_LIST if c in text]
