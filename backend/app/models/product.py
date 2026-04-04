from pydantic import BaseModel, Field
from typing import List, Optional

class ProductSchema(BaseModel):
    id: str
    name: str
    brand: str
    category: str
    gender: str = "unisex"
    price: float
    currency: str = "INR"
    image_url: str = ""
    buy_url: str = ""
    occasions: List[str] = []
    style_tags: List[str] = []
    colors: List[str] = []
    rating: float = 3.5

class ProductInDB(ProductSchema):
    embedding: Optional[List[float]] = None
