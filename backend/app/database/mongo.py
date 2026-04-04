"""
mongo.py — Async MongoDB client using Motor
"""

import os
from motor.motor_asyncio import AsyncIOMotorClient
from typing import List, Optional

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME   = "smart_outfit"

_client: Optional[AsyncIOMotorClient] = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGO_URI)
    return _client


def get_db():
    return get_client()[DB_NAME]


async def get_products_by_category(
    category: str,
    limit: int = 500,
) -> List[dict]:
    """Fetch products for a given category."""
    col  = get_db()["products"]
    docs = await col.find(
        {"category": category},
        {"_id": 1, "name": 1, "brand": 1, "category": 1, "price": 1,
         "currency": 1, "occasions": 1, "style_tags": 1, "colors": 1,
         "gender": 1, "image_url": 1, "buy_url": 1, "rating": 1, "embedding": 1}
    ).limit(limit).to_list(length=limit)

    # Convert ObjectId to string
    for d in docs:
        d["_id"] = str(d["_id"])
    return docs


async def upsert_product(product: dict) -> str:
    """Insert or update a product by (name, brand)."""
    col = get_db()["products"]
    result = await col.update_one(
        {"name": product["name"], "brand": product["brand"]},
        {"$set": product},
        upsert=True,
    )
    return str(result.upserted_id or "updated")


async def get_product_count() -> int:
    return await get_db()["products"].count_documents({})
