from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import asyncio
import hashlib
import json

from app.services.budget_allocator import allocate_budget, BudgetAllocation
from app.services.recommendation_engine import (
    ContentBasedRanker, OutfitComposer, ProductWrapper
)
from app.database.database import get_session, init_db
from app.database.crud import get_ranked_products
from app.database.redis_client import get_cached, set_cached
from app.routers import products
from sqlalchemy.ext.asyncio import AsyncSession

app = FastAPI(
    title="Smart Outfit Recommendation API",
    version="1.1.0",
    description="AI-powered outfit recommendations using PostgreSQL and pgvector"
)

app.include_router(products.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://smartoutfit.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ranker  = ContentBasedRanker()
composer = OutfitComposer(ranker)

@app.on_event("startup")
async def on_startup():
    await init_db()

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
    return {"status": "ok", "db": "postgresql"}

@app.post("/api/recommend", response_model=RecommendResponse)
async def recommend(req: RecommendRequest, session: AsyncSession = Depends(get_session)):
    # Cache key
    cache_key = "rec:" + hashlib.md5(req.json().encode()).hexdigest()
    cached = await get_cached(cache_key)
    if cached:
        return json.loads(cached)

    # 1. Budget allocation
    try:
        allocation: BudgetAllocation = allocate_budget(
            total_budget=req.budget,
            occasion=req.occasion,
            user_overrides=req.budget_overrides,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 2. Get user preference embedding
    pref_emb = ranker.embed_tags(req.style_preferences)

    # 3. Fetch and rank products from DB in parallel
    tops_task = get_ranked_products(session, "top", allocation.top, req.occasion, req.gender, pref_emb)
    bottoms_task = get_ranked_products(session, "bottom", allocation.bottom, req.occasion, req.gender, pref_emb)
    shoes_task = get_ranked_products(session, "shoes", allocation.shoes, req.occasion, req.gender, pref_emb)
    acc_task = get_ranked_products(session, "accessory", allocation.accessory, req.occasion, req.gender, pref_emb)

    tops_db, bottoms_db, shoes_db, acc_db = await asyncio.gather(
        tops_task, bottoms_task, shoes_task, acc_task
    )

    # 4. Wrap for composer
    tops = [ProductWrapper(p) for p in tops_db]
    bottoms = [ProductWrapper(p) for p in bottoms_db]
    shoes = [ProductWrapper(p) for p in shoes_db]
    accessories = [ProductWrapper(p) for p in acc_db]

    if not tops or not bottoms or not shoes:
        raise HTTPException(
            status_code=404,
            detail="Not enough products found within your budget. Try increasing the budget."
        )

    # 5. Compose outfits
    outfits = composer.compose(
        tops, bottoms, shoes, accessories,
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
