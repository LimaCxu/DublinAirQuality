from fastapi import Request

from src.utils.mongoDB import MongoConnection


async def get_mongo(request: Request) -> MongoConnection:
    return request.app.state.mongo