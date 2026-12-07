"""
store clean data in postgreSQL: combine air quality data with meteorology
"""
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils import deps
from src.utils.sql_model import CleanedHourlyData
from src.utils.mongoDB import MongoConnection


router = APIRouter()

@router.post("/save-cleaned-data", status_code=status.HTTP_201_CREATED)
async def save_cleaned_data(
    *, 
    db: AsyncSession = Depends(deps.get_db),
    mongo: MongoConnection = Depends(deps.get_mongo),
):
    data = []
    meteorology_hourly = {
        row["datetime"]: row
        async for row in mongo.db["meteorology_hourly"].find()
    }
    air_quality_hourly = mongo.db["air_quality_hourly"].find()
    async for air in air_quality_hourly:
        hour = air["datetime"]
        meteorology = meteorology_hourly.get(hour)

        if meteorology is None:
            continue

        data.append({
            "monitor": air["monitor"],
            "datetime_utc": datetime.fromisoformat(air["datetime"]).replace(tzinfo=UTC),

            # air
            "no2": air.get("no2"),
            "o3": air.get("o3"),
            "pm1": air.get("pm1"),
            "pm2_5": air.get("pm2_5"),
            "pm4": air.get("pm4"),
            "pm10": air.get("pm10"),

            # meteorology
            "temperature_2m": meteorology.get("temperature_2m"),
            "relative_humidity_2m": meteorology.get("relative_humidity_2m"),
            "wind_speed_10m": meteorology.get("wind_speed_10m"),
            "wind_direction_10m": meteorology.get("wind_direction_10m"),
            "precipitation": meteorology.get("precipitation"),
            "pressure_msl": meteorology.get("pressure_msl"),
        })

    if data:
        res = (
            insert(CleanedHourlyData)
            .on_conflict_do_nothing(constraint="uq_monitor_hour")
            .returning(CleanedHourlyData.id)
        )
        async with db.begin():
            inserted_ids = await db.scalars(res, data)
            inserted = len(inserted_ids.all())

        return {"matched": len(data), "inserted": inserted}
    else:
        return {"matched": 0, "inserted": 0}