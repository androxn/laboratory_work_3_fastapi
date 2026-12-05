from functools import lru_cache

from pydantic import BaseModel, Field


class Settings(BaseModel):
    default_page_size: int = Field(default=5, ge=1)
    max_page_size: int = Field(default=20, ge=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
