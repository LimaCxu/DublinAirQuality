"""
training processing
"""
from datetime import UTC, timedelta

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils import deps
from src.utils.sql_model import CleanedHourlyData
from src.utils.postgre_crud import DBCRUD


router = APIRouter()

@router.post("/load-training", status_code=status.HTTP_200_OK)
async def load_training(
    *, 
    db: AsyncSession = Depends(deps.get_db),
):
    crud = DBCRUD(db, CleanedHourlyData)
    rows = await crud.get_all(order_by=CleanedHourlyData.datetime_utc)
    data = []

    # Skip pairs that are not exactly one hour apart
    for current, following in zip(rows, rows[1:]):
        hour = current.datetime_utc.astimezone(UTC)
        target_time = following.datetime_utc.astimezone(UTC)

        if target_time - hour != timedelta(hours=1):
            continue

        if hour.year < 2025 or target_time.year not in (2025, 2026):
            continue

        sample = {
            "pm2_5": current.pm2_5,
            "temperature_2m": current.temperature_2m,
            "relative_humidity_2m": current.relative_humidity_2m,
            "wind_speed_10m": current.wind_speed_10m,
            "target_time": target_time,
            "target_pm25": following.pm2_5,
        }

        if None not in sample.values():
            data.append(sample)

    train_count = sum(row["target_time"].year == 2025 for row in data)

    return {
        "train_samples": train_count,
        "test_samples": len(data) - train_count,
        "sample": data
    }