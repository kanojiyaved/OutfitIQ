from fastapi import APIRouter, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from app.database.database import get_session
from app.models.product import Product

router = APIRouter(prefix="/api/products", tags=["products"])

@router.get("/{category}")
async def list_products(
    category: str, 
    limit: int = Query(default=20, le=100),
    session: AsyncSession = Depends(get_session)
):
    query = select(Product).where(Product.category == category).limit(limit)
    result = await session.execute(query)
    products = result.scalars().all()
    return {"products": products, "category": category, "count": len(products)}
