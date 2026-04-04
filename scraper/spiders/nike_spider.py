"""
nike_spider.py — Scrapy + Playwright spider for Nike India
"""

import scrapy
from scrapy_playwright.page import PageMethod
import re
from datetime import datetime

OCCASION_MAP = {
    "running":   ["sport"],
    "training":  ["sport"],
    "gym":       ["sport"],
    "yoga":      ["sport"],
    "tennis":    ["sport"],
    "football":  ["sport"],
    "basketball": ["sport"],
    "lifestyle": ["casual"],
    "casual":    ["casual"],
    "sneaker":   ["casual", "sport"],
    "court":     ["casual", "sport"],
    "air max":   ["casual", "sport"],
    "air force": ["casual"],
    "jordan":    ["casual", "party"],
    "blazer":    ["casual", "party"],
}

STYLE_TAG_MAP = {
    "oversized": ["oversized", "relaxed"],
    "slim":      ["slim", "fitted"],
    "graphic":   ["graphic", "streetwear"],
    "essential": ["minimal", "classic"],
    "pro":       ["performance", "sport"],
    "dri-fit":   ["technical", "sport"],
    "fleece":    ["cozy", "casual"],
    "woven":     ["lightweight", "sport"],
}


class NikeSpider(scrapy.Spider):
    name  = "nike"
    brand = "Nike"
    source = "nike.com/in"

    start_urls = [
        "https://www.nike.com/in/w/mens-shoes-nik1zy7ok",
        "https://www.nike.com/in/w/womens-shoes-5e1x6zy7ok",
        "https://www.nike.com/in/w/mens-tops-shirts-9om13zy7ok",
        "https://www.nike.com/in/w/womens-tops-shirts-5e1x6z9om13",
        "https://www.nike.com/in/w/mens-trousers-tights-6j4abzy7ok",
        "https://www.nike.com/in/w/womens-trousers-tights-6j4abz5e1x6",
    ]

    custom_settings = {
        "DOWNLOAD_HANDLERS": {
            "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
            "http":  "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
        },
        "PLAYWRIGHT_BROWSER_TYPE": "chromium",
        "PLAYWRIGHT_LAUNCH_OPTIONS": {"headless": True},
        "DOWNLOAD_DELAY": 3,
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 1.0,
        "ROBOTSTXT_OBEY": True,
    }

    def start_requests(self):
        for url in self.start_urls:
            gender   = "female" if "/womens-" in url else "male"
            category = self._url_to_category(url)
            yield scrapy.Request(
                url,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_methods": [
                        PageMethod("wait_for_selector", "div[data-testid='product-card']"),
                        PageMethod("evaluate", "window.scrollTo(0, document.body.scrollHeight)"),
                        PageMethod("wait_for_timeout", 2500),
                    ],
                    "gender":   gender,
                    "category": category,
                },
                callback=self.parse_listing,
            )

    def _url_to_category(self, url: str) -> str:
        if "shoes" in url:
            return "shoes"
        if any(k in url for k in ["tops", "shirts", "hoodies", "jackets"]):
            return "top"
        if any(k in url for k in ["trousers", "tights", "shorts", "joggers"]):
            return "bottom"
        return "top"

    async def parse_listing(self, response):
        page = response.meta.get("playwright_page")
        if page:
            await page.close()

        gender   = response.meta["gender"]
        category = response.meta["category"]

        for card in response.css("div[data-testid='product-card']"):
            name_raw  = card.css("div.product-card__title::text").get("").strip()
            subtitle  = card.css("div.product-card__subtitle::text").get("").strip()
            price_str = card.css("div.product-price::text").get("0")
            image_url = card.css("img.product-card__hero-image::attr(src)").get("")
            link      = card.css("a.product-card__link-overlay::attr(href)").get("")

            price = self._clean_price(price_str)
            if price <= 0 or not name_raw:
                continue

            combined = f"{name_raw} {subtitle}".lower()
            occasions  = self._infer_occasions(combined)
            style_tags = self._infer_tags(combined)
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
                "buy_url":    f"https://www.nike.com{link}" if link.startswith("/") else link,
                "occasions":  occasions,
                "style_tags": style_tags,
                "colors":     colors,
                "source":     self.source,
                "scraped_at": datetime.utcnow().isoformat(),
                "rating":     None,
            }

        next_page = response.css("button[aria-label='Next Page']::attr(data-url)").get()
        if next_page:
            yield response.follow(
                next_page,
                meta={"playwright": True, "gender": gender, "category": category},
                callback=self.parse_listing,
            )

    @staticmethod
    def _clean_price(price_str: str) -> float:
        cleaned = re.sub(r"[^\d.]", "", price_str.replace(",", ""))
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    @staticmethod
    def _infer_occasions(name: str) -> list:
        found = set()
        for keyword, occasions in OCCASION_MAP.items():
            if keyword in name:
                found.update(occasions)
        return list(found) or ["casual"]

    @staticmethod
    def _infer_tags(name: str) -> list:
        found = set()
        for keyword, tags in STYLE_TAG_MAP.items():
            if keyword in name:
                found.update(tags)
        return list(found)

    @staticmethod
    def _infer_colors(name: str) -> list:
        known = [
            "black", "white", "navy", "blue", "red", "green", "grey", "gray",
            "beige", "brown", "pink", "yellow", "orange", "olive", "cream",
            "purple", "volt", "infrared", "platinum", "silver", "gold",
        ]
        return [c for c in known if c in name]
