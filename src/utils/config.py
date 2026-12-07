import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    DUBLIN_LONGITUDE:str
    DUBLIN_LATITUDE:str
    OUTPUT_DIR:str
    # MongoDB Config
    MONGO_URL: Optional[str] = None
    MONGO_IP: str
    MONGO_PORT: int
    MONGO_PWD: str
    MONGO_USER: str
    MONGO_DB: str
    MONGO_AUTH_DB: str
    # Air Quality API Config
    AIR_USERNAME: str
    AIR_PASSWORD: str
    AIR_MONITOR: str
    AIR_URL: str
    # Meteorology API Config
    METEOROLOGY_URL: str
    METEOROLOGY_PARAM: str
    METEOROLOGY_TIMEZONE: str
    # PostgreSQL config
    PostgreSQL_IP: str
    PostgreSQL_PORT: int
    PostgreSQL_USER: str
    PostgreSQL_PWD: str
    PostgreSQL_DB: str
    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings(_env_file=ENV_FILE, _env_file_encoding="utf-8")


@lru_cache()
def get_config():
    return Settings()
