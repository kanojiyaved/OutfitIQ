from sqlmodel import select, and_, or_, col
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.product import Product
from typing import List, Optional

async def get_ranked_products(
    session: AsyncSession,
    category: str,
    max_price: float,
    occasion: str,
    gender: str = "unisex",
    embedding: Optional[List[float]] = None,
    limit: int = 20
) -> List[Product]:
    """
    Fetch and rank products using Stage 1 (filter) and Stage 2 (vector similarity).
    """
    # 1. Base query with Stage 1 filters
    query = select(Product).where(
        and_(
            Product.category == category,
            Product.price <= max_price,
            or_(
                Product.gender == gender,
                Product.gender == "unisex"
            )
        )
    )
    
    # Occasion filter (occasion is JSONB array)
    query = query.where(
        Product.occasions.contains([occasion]) | Product.occasions.contains(["all"])
    )

    # 2. Stage 2: Vector Search (if embedding provided)
    if embedding:
        # Using Cosine Distance (<=>) operator from pgvector
        query = query.order_by(Product.embedding.cosine_distance(embedding))
    else:
        # Fallback: rank by rating
        query = query.order_by(Product.rating.desc())

    query = query.limit(limit)
    
    result = await session.execute(query)
    return result.scalars().all()
