"""
pipelines/mongo_writer.py
Scrapy pipeline: clean → deduplicate → upsert to MongoDB
"""

import os
import re
import logging
from datetime import datetime
from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError

logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME   = "smart_outfit"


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
            raise Exception(f"Missing name/brand, dropping: {item}")

        # Normalize price
        price = item.get("price", 0)
        try:
            price = float(price)
        except (TypeError, ValueError):
            raise Exception(f"Invalid price: {price}")

        if not (self.MIN_PRICE <= price <= self.MAX_PRICE):
            raise Exception(f"Price out of range ({price}), dropping")

        # Normalize category
        cat = (item.get("category") or "").lower().strip()
        if cat not in self.VALID_CATEGORIES:
            raise Exception(f"Unknown category: {cat}")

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
            rating = 3.5   # neutral default
        rating = max(1.0, min(5.0, float(rating)))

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


class MongoWriterPipeline:
    """
    Stage 2: Batch upsert cleaned items into MongoDB.
    Deduplicates by (name, brand) pair.
    """

    BATCH_SIZE = 100

    def __init__(self):
        self.client = None
        self.col    = None
        self._buffer = []

    def open_spider(self, spider):
        self.client = MongoClient(MONGO_URI)
        self.col    = self.client[DB_NAME]["products"]

        # Indexes for fast lookup
        self.col.create_index([("name", 1), ("brand", 1)], unique=True)
        self.col.create_index([("category", 1)])
        self.col.create_index([("price", 1)])
        self.col.create_index([("occasions", 1)])
        self.col.create_index([("gender", 1)])

        logger.info(f"[MongoWriter] Connected to {DB_NAME}.products")

    def process_item(self, item, spider):
        self._buffer.append(dict(item))
        if len(self._buffer) >= self.BATCH_SIZE:
            self._flush()
        return item

    def close_spider(self, spider):
        if self._buffer:
            self._flush()
        if self.client:
            self.client.close()
        logger.info("[MongoWriter] Connection closed")

    def _flush(self):
        if not self._buffer:
            return

        ops = []
        for doc in self._buffer:
            # Remove _id if None (let MongoDB generate it on insert)
            if doc.get("_id") is None:
                doc.pop("_id", None)

            ops.append(UpdateOne(
                {"name": doc["name"], "brand": doc["brand"]},
                {"$set": doc},
                upsert=True,
            ))

        try:
            result = self.col.bulk_write(ops, ordered=False)
            logger.info(
                f"[MongoWriter] Flushed {len(ops)}: "
                f"{result.upserted_count} inserted, {result.modified_count} updated"
            )
        except BulkWriteError as bwe:
            logger.warning(f"[MongoWriter] BulkWriteError: {bwe.details}")

        self._buffer.clear()
