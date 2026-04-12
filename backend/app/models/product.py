from sqlmodel import SQLModel, Field, Column
from sqlalchemy.dialects.postgresql import JSONB
from typing import List, Optional
import numpy as np
from pgvector.sqlalchemy import Vector

class Product(SQLModel, table=True):
    id: Optional[str] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    brand: str = Field(index=True)
    category: str = Field(index=True)
    gender: str = Field(default="unisex", index=True)
    price: float = Field(index=True)
    currency: str = "INR"
    image_url: str = ""
    buy_url: str = ""
    occasions: List[str] = Field(default=[], sa_column=Column(JSONB))
    style_tags: List[str] = Field(default=[], sa_column=Column(JSONB))
    colors: List[str] = Field(default=[], sa_column=Column(JSONB))
    rating: float = 3.5
    embedding: Optional[List[float]] = Field(default=None, sa_column=Column(Vector(5000)))

    class Config:
        arbitrary_types_allowed = True
