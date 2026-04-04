from pydantic import BaseModel, EmailStr
from typing import List, Optional

class UserPreferences(BaseModel):
    gender: str = "unisex"
    style_tags: List[str] = []
    saved_outfits: List[str] = []

class UserSchema(BaseModel):
    id: Optional[str] = None
    email: EmailStr
    name: str
    preferences: UserPreferences = UserPreferences()
