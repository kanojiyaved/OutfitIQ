"""
main.py — FastAPI application entry point
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import asyncio

from app.services.budget_allocator import allocate_budget, BudgetAllocation
from app.services.recommendation_engine import (
    ContentBasedRanker, OutfitComposer, filter_products, Product
)
from app.database.mongo import get_products_by_category
from app.database.redis_client import get_cached, set_cached
import json, hashlib

app = FastAPI(
    title="Smart Outfit Recommendation API",
    version="1.0.0",
    description="AI-powered outfit recommendations based on budget and occasion"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://smartoutfit.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ranker  = ContentBasedRanker()
composer = OutfitComposer(ranker)


# ─── Request / Response schemas ───────────────────────────────────────────────

class RecommendRequest(BaseModel):
    budget: float = Field(..., gt=0, description="Total budget in INR")
    occasion: str = Field(..., description="casual | formal | sport | party | beach")
    gender: str   = Field(default="unisex", description="male | female | unisex")
    style_preferences: List[str] = Field(default=[], description="e.g. ['minimal','streetwear']")
    budget_overrides: Optional[Dict[str, float]] = None
    max_outfits: int = Field(default=5, ge=1, le=10)


class ProductOut(BaseModel):
    id: str
    name: str
    brand: str
    price: float
    image_url: str
    buy_url: str
    rating: float
    colors: List[str]
    style_tags: List[str]


class OutfitOut(BaseModel):
    top: ProductOut
    bottom: ProductOut
    shoes: ProductOut
    accessory: Optional[ProductOut]
    total_price: float


class RecommendResponse(BaseModel):
    outfits: List[OutfitOut]
    budget_breakdown: Dict[str, float]
    occasion: str


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/recommend", response_model=RecommendResponse)
async def recommend(req: RecommendRequest):
    # Cache key
    cache_key = "rec:" + hashlib.md5(req.json().encode()).hexdigest()
    cached = await get_cached(cache_key)
    if cached:
        return json.loads(cached)

    # Budget allocation
    try:
        allocation: BudgetAllocation = allocate_budget(
            total_budget=req.budget,
            occasion=req.occasion,
            user_overrides=req.budget_overrides,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Fetch products from DB for each category in parallel
    tops_raw, bottoms_raw, shoes_raw, acc_raw = await asyncio.gather(
        get_products_by_category("top"),
        get_products_by_category("bottom"),
        get_products_by_category("shoes"),
        get_products_by_category("accessory"),
    )

    # Convert to Product objects
    tops      = [Product(p) for p in tops_raw]
    bottoms   = [Product(p) for p in bottoms_raw]
    shoes     = [Product(p) for p in shoes_raw]
    accessories = [Product(p) for p in acc_raw]

    # Stage 1: Hard filter by budget + occasion + gender
    filtered_tops   = filter_products(tops,        "top",       allocation.top,       req.occasion, req.gender)
    filtered_bottoms = filter_products(bottoms,    "bottom",    allocation.bottom,    req.occasion, req.gender)
    filtered_shoes  = filter_products(shoes,       "shoes",     allocation.shoes,     req.occasion, req.gender)
    filtered_acc    = filter_products(accessories, "accessory", allocation.accessory, req.occasion, req.gender)

    if not filtered_tops or not filtered_bottoms or not filtered_shoes:
        raise HTTPException(
            status_code=404,
            detail="Not enough products found within your budget. Try increasing the budget."
        )

    # Stage 2: ML-ranked outfit composition
    outfits = composer.compose(
        filtered_tops, filtered_bottoms, filtered_shoes, filtered_acc,
        req.style_preferences,
        max_outfits=req.max_outfits,
    )

    response = {
        "outfits": [o.to_dict() for o in outfits],
        "budget_breakdown": allocation.to_dict(),
        "occasion": req.occasion,
    }

    # Cache for 10 minutes
    await set_cached(cache_key, json.dumps(response), ttl=600)
    return response


@app.get("/api/products/{category}")
async def get_products(category: str, limit: int = 20):
    """Browse products by category."""
    products = await get_products_by_category(category, limit=limit)
    return {"products": products, "category": category}


@app.get("/api/occasions")
async def get_occasions():
    return {
        "occasions": [
            {"id": "casual",  "label": "Casual",  "emoji": "👕"},
            {"id": "formal",  "label": "Formal",  "emoji": "👔"},
            {"id": "sport",   "label": "Sport",   "emoji": "⚡"},
            {"id": "party",   "label": "Party",   "emoji": "🎉"},
            {"id": "beach",   "label": "Beach",   "emoji": "🏖️"},
        ]
    }
