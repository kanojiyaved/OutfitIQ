from sqlmodel import SQLModel, Field, Column
from sqlalchemy.dialects.postgresql import JSONB
from pydantic import EmailStr
from typing import List, Optional

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: EmailStr = Field(index=True, unique=True)
    name: str
    style_tags: List[str] = Field(default=[], sa_column=Column(JSONB))
    gender_preference: str = "unisex"
