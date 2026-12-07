"""
MongoDB CRUD
refer mongodb-with-fastapi: https://github.com/mongodb-developer/mongodb-with-fastapi/tree/master
"""

from pymongo import AsyncMongoClient, ReturnDocument
from src.utils.config import settings


class MongoConnection:
    def __init__(self):
        self.client = AsyncMongoClient(
            host=settings.MONGO_IP,
            port=settings.MONGO_PORT,
            username=settings.MONGO_USER,
            password=settings.MONGO_PWD,
            authSource=settings.MONGO_AUTH_DB,
            serverSelectionTimeoutMS=5000,
        )
        self.db = self.client[settings.MONGO_DB]

    async def ping(self):
        return await self.client.admin.command("ping")

    async def insert_one(self, collection: str, document: str):
        """insert one report, and return this port ID"""
        result = await self.db[collection].insert_one(document)
        return result.inserted_id

    async def bulk_write(self, collection: str, operations):
        return await self.db[collection].bulk_write(operations)

    async def find_one(self, collection: str, _id: str):
        return await self.db[collection].find_one({"_id": _id})

    async def find_all(self, collection: str, length=None):
        return await self.db[collection].find().to_list(length=length)

    async def update_one(self, collection: str, _id: str, changes: dict):
        return await self.db[collection].find_one_and_update(
            {"_id": _id},
            {"$set": changes},
            return_document=ReturnDocument.AFTER,
        )

    async def delete_one(self, collection: str, _id: str):
        result = await self.db[collection].delete_one({"_id": _id})
        return result.deleted_count == 1

    async def close(self):
        await self.client.close()
