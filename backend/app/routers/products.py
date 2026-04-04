from fastapi import APIRouter, Query
from app.database.mongo import get_products_by_category

router = APIRouter(prefix="/api/products", tags=["products"])

@router.get("/{category}")
async def list_products(category: str, limit: int = Query(default=20, le=100)):
    products = await get_products_by_category(category, limit=limit)
    return {"products": products, "category": category, "count": len(products)}
