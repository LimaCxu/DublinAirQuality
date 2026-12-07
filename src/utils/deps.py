from fastapi import Request
from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils.mongoDB import MongoConnection
from src.utils.postgresql import AsyncSessionLocal


async def get_mongo(request: Request) -> MongoConnection:
    return request.app.state.mongo

async def get_db() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session