"""
zara_spider.py — Scrapy + Playwright spider for Zara India
Scrapes product name, price, image, category, and product URL.

Run with:
    scrapy crawl zara -o data/raw/zara.json

Legal note: Only scrape publicly accessible pages.
Respect robots.txt. Add delays to avoid overloading servers.
"""

import scrapy
from scrapy_playwright.page import PageMethod
import re
from datetime import datetime


OCCASION_MAP = {
    "suit":      ["formal"],
    "blazer":    ["formal", "party"],
    "shirt":     ["formal", "casual", "party"],
    "tshirt":    ["casual", "sport"],
    "t-shirt":   ["casual", "sport"],
    "jeans":     ["casual"],
    "trouser":   ["formal", "casual"],
    "shorts":    ["casual", "beach", "sport"],
    "dress":     ["party", "casual"],
    "sneaker":   ["casual", "sport"],
    "oxford":    ["formal"],
    "sandal":    ["beach", "casual"],
    "heels":     ["party", "formal"],
    "loafer":    ["formal", "casual"],
}

STYLE_TAG_MAP = {
    "oversized": ["oversized", "relaxed"],
    "slim":      ["slim", "fitted"],
    "mini":      ["short", "casual"],
    "floral":    ["floral", "feminine"],
    "stripe":    ["stripe", "classic"],
    "cargo":     ["cargo", "streetwear", "utility"],
    "linen":     ["linen", "summer", "breathable"],
    "leather":   ["leather", "edgy"],
}


class ZaraSpider(scrapy.Spider):
    name = "zara"
    brand = "Zara"
    source = "zara.com/in"
    start_urls = [
        "https://www.zara.com/in/en/man-shirts-l737.html",
        "https://www.zara.com/in/en/man-trousers-l672.html",
        "https://www.zara.com/in/en/man-shoes-l841.html",
        "https://www.zara.com/in/en/woman-dresses-l1066.html",
        "https://www.zara.com/in/en/woman-shirts-l1217.html",
        "https://www.zara.com/in/en/woman-shoes-l1251.html",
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
            gender = "female" if "/woman-" in url else "male"
            category = self._url_to_category(url)
            yield scrapy.Request(
                url,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_methods": [
                        PageMethod("wait_for_selector", "ul.product-grid__product-list"),
                        PageMethod("evaluate", "window.scrollTo(0, document.body.scrollHeight)"),
                        PageMethod("wait_for_timeout", 2000),
                    ],
                    "gender": gender,
                    "category": category,
                },
                callback=self.parse_listing,
            )

    def _url_to_category(self, url: str) -> str:
        if any(k in url for k in ["shirts", "tshirts", "tops", "dresses", "blouse"]):
            return "top"
        if any(k in url for k in ["trousers", "jeans", "shorts", "skirts"]):
            return "bottom"
        if "shoes" in url:
            return "shoes"
        if any(k in url for k in ["bags", "belts", "scarves", "jewel"]):
            return "accessory"
        return "top"

    async def parse_listing(self, response):
        page = response.meta.get("playwright_page")
        if page:
            await page.close()

        gender   = response.meta["gender"]
        category = response.meta["category"]

        for item in response.css("li.product-grid-product"):
            name_raw = item.css("h3.product-grid-product-info__name::text").get("")
            price_str = item.css("span.price__amount-current::text").get("0")
            image_url = item.css("img::attr(src)").get("")
            product_url = item.css("a::attr(href)").get("")

            price = self._clean_price(price_str)
            if price <= 0:
                continue

            name_lower = name_raw.lower()
            occasions  = self._infer_occasions(name_lower)
            style_tags = self._infer_tags(name_lower)
            colors     = self._infer_colors(name_lower)

            yield {
                "_id":         None,   # set by DB on insert
                "name":        name_raw.strip(),
                "brand":       self.brand,
                "category":    category,
                "gender":      gender,
                "price":       price,
                "currency":    "INR",
                "image_url":   image_url,
                "buy_url":     f"https://www.zara.com{product_url}" if product_url.startswith("/") else product_url,
                "occasions":   occasions,
                "style_tags":  style_tags,
                "colors":      colors,
                "source":      self.source,
                "scraped_at":  datetime.utcnow().isoformat(),
                "rating":      None,   # Zara doesn't show ratings; filled by heuristic later
            }

        # Pagination
        next_page = response.css("a[aria-label='Next page']::attr(href)").get()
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
        known_colors = [
            "black", "white", "navy", "blue", "red", "green", "grey", "gray",
            "beige", "brown", "pink", "yellow", "orange", "olive", "cream",
            "maroon", "burgundy", "teal", "purple", "gold", "silver",
        ]
        return [c for c in known_colors if c in name]
