"""
Store air quality data in MongoDB
"""

import httpx

from datetime import UTC, date, datetime, time, timedelta
from fastapi import APIRouter, Request, status, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel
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
            except Exception as e:
                raise (status.HTTP_500_INTERNAL_SERVER_ERROR, f"error: {e}")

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
        "monitor": monitor,
        "batches": batches,
        "received": received,
        "inserted": inserted,
    }
