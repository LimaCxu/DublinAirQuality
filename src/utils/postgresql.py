from sqlalchemy import URL
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from src.utils.config import settings


class Base(DeclarativeBase):
    pass


database_url = URL.create(
    "postgresql+psycopg",
    username=settings.PostgreSQL_USER,
    password=settings.PostgreSQL_PWD,
    host=settings.PostgreSQL_IP,
    port=settings.PostgreSQL_PORT,
    database=settings.PostgreSQL_DB,
)

engine = create_async_engine(database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)