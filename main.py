from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.storage.store_nosql import router as nosql_router
from src.utils.mongoDB import MongoConnection


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo = MongoConnection()
    try:
        await mongo.client.admin.command("ping")
        app.state.mongo = mongo
        yield
    finally:
        await mongo.close()


app = FastAPI(title="Dublin Air Quality", lifespan=lifespan)
app.include_router(nosql_router)