"""
Store air quality data & meteorology  in MongoDB
"""

import httpx

from datetime import UTC, date, datetime, time, timedelta
from fastapi import APIRouter, status, Depends, HTTPException
from pymongo import ReplaceOne
from src.utils import deps, config
from src.utils.mongoDB import MongoConnection

router = APIRouter()

"""
transform date type
"""


def unix_seconds(day: date) -> int:
    return int(datetime.combine(day, time.min, tzinfo=UTC).timestamp())


@router.post("/air-quality", status_code=status.HTTP_201_CREATED)
async def save_air_quality(
    *, db: MongoConnection = Depends(deps.get_mongo), start: date, end: date
):
    """
    store air quality data in MongoDB
    """
    if start >= end:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "end must be later than start")

    collection = db.db["air_quality_hourly"]
    monitor = config.settings.AIR_MONITOR
    current = start
    batches = 0
    received = 0
    inserted = 0
    async with httpx.AsyncClient(timeout=10) as client:
        while current < end:
            # because API limitetion is 28 days
            batch_end = min(current + timedelta(days=28), end)
            try:
                response = await client.post(
                    url=config.settings.AIR_URL,
                    data={
                        "username": config.settings.AIR_USERNAME,
                        "password": config.settings.AIR_PASSWORD,
                        "monitor": config.settings.AIR_MONITOR,
                        "start": unix_seconds(current),
                        "end": unix_seconds(batch_end),
                    },
                )
                response.raise_for_status()
                rows = response.json()
            except (httpx.HTTPError, ValueError) as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Air-Quality request failed",
                ) from exc

            seen_times = set()
            data = []
            for row in rows:
                date_time = row["datetime"]
                if date_time not in seen_times:
                    document_id = f"{monitor}:{date_time}"
                    document = {**row, "_id": document_id, "monitor": monitor}
                    data.append(ReplaceOne({"_id": document_id}, document, upsert=True))
            if data:
                # insert all datasets
                result = await collection.bulk_write(data)
                inserted += result.upserted_count

            received += len(rows)
            batches += 1
            current = batch_end

    return {
        "received": received,
    }


@router.post("/save-meteorology", status_code=status.HTTP_201_CREATED)
async def save_meteorology(
    *, db: MongoConnection = Depends(deps.get_mongo), start: date, end: date
):
    if start > end:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "end must be later than start")
    collection = db.db["meteorology_hourly"]

    async with httpx.AsyncClient(timeout=10) as client:
        try:
            response = await client.get(
                url=config.settings.METEOROLOGY_URL,
                params={
                    "latitude": config.settings.DUBLIN_LATITUDE,
                    "longitude": config.settings.DUBLIN_LONGITUDE,
                    "start_date": start,
                    "end_date": end,
                    "hourly": config.settings.METEOROLOGY_PARAM,
                    "timezone": config.settings.METEOROLOGY_TIMEZONE
                },
            )
            response.raise_for_status()
            rows = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Open-Meteo request failed",
            ) from exc

        data = []
        hourly = rows["hourly"]
        fields = config.settings.METEOROLOGY_PARAM.split(",")
        for i, date_time in enumerate(hourly["time"]):
            document_id = f"open-meteo:dublin:{date_time}"
            document = {
                "_id": document_id,
                "datetime": datetime.fromisoformat(date_time).strftime("%Y-%m-%d %H:%M:%S"),
                **{field: hourly[field][i] for field in fields},
            }
            data.append(ReplaceOne({"_id": document_id}, document, upsert=True))
        if data:
            # insert all datasets
            result = await collection.bulk_write(data)
        return {
            "received": len(data),
        }