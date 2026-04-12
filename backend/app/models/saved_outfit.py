from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List

class SavedOutfit(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    
    top_id: str = Field(foreign_key="product.id")
    bottom_id: str = Field(foreign_key="product.id")
    shoes_id: str = Field(foreign_key="product.id")
    accessory_id: Optional[str] = Field(default=None, foreign_key="product.id")
    
    total_price: float
    occasion: str
    
    # Relationships for easier access if needed
    # user: "User" = Relationship(back_populates="saved_outfits")
