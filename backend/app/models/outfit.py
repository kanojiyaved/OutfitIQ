from pydantic import BaseModel
from typing import Optional
from app.models.product import ProductSchema

class OutfitSchema(BaseModel):
    top: ProductSchema
    bottom: ProductSchema
    shoes: ProductSchema
    accessory: Optional[ProductSchema] = None
    total_price: float
