from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.storage.store_nosql import router as nosql_router
from src.storage.store_sql import router as sql_router
from src.analysis.algorithms import router as algorithms_router
from src.analysis.graph import router as graph_router
from src.analysis.year_25_forecast import router as forecast_router
from src.utils.mongoDB import MongoConnection
from src.utils.postgresql import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo = MongoConnection()
    try:
        # auto create database
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        await mongo.ping()
        app.state.mongo = mongo
        yield
    finally:
        try:
            await mongo.close()
        finally:
            await engine.dispose()


app = FastAPI(title="Dublin Air Quality", lifespan=lifespan)
app.include_router(nosql_router)
app.include_router(sql_router)
app.include_router(algorithms_router)
app.include_router(graph_router)
app.include_router(forecast_router)