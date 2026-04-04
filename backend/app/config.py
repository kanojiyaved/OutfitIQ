import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    mongo_uri: str = "mongodb://localhost:27017"
    redis_url: str = "redis://localhost:6379"
    db_name: str = "smart_outfit"
    api_prefix: str = "/api"
    debug: bool = False

    class Config:
        env_file = ".env"

settings = Settings()
