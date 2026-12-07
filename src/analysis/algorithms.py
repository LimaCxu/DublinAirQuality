"""
training processing
"""
import pandas as pd
from pathlib import Path
from datetime import UTC, timedelta

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils import deps
from src.utils.sql_model import CleanedHourlyData
from src.utils.postgre_crud import DBCRUD
from src.utils.config import settings

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

router = APIRouter()

@router.post("/load-training", status_code=status.HTTP_200_OK)
async def load_training(
    *, 
    db: AsyncSession = Depends(deps.get_db),
):
    crud = DBCRUD(db, CleanedHourlyData)
    rows = await crud.get_all(order_by=CleanedHourlyData.datetime_utc)
    train_data = []
    test_data = []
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
            if target_time.year == 2025:
                train_data.append(sample)
            elif target_time.year == 2026:
                test_data.append(sample)

    return {
        "train_data": train_data,
        "test_data": test_data
    }


@router.post("/training", status_code=status.HTTP_200_OK)
async def training(
    *, 
    db: AsyncSession = Depends(deps.get_db),
):
    # training data: 2025
    # testing data: 2026
    data = await load_training(db=db)
    train_data = pd.DataFrame(data['train_data'])
    test_data = pd.DataFrame(data['test_data'])

    y_train = train_data["target_pm25"].to_numpy()
    y_test = test_data["target_pm25"].to_numpy()

    pm25_features = ["pm2_5"]
    weather_features = [
        "pm2_5",
        "temperature_2m",
        "relative_humidity_2m",
        "wind_speed_10m",
    ]

    pm25_model = LinearRegression().fit(train_data[pm25_features], y_train)
    weather_model = LinearRegression().fit(train_data[weather_features], y_train)

    pm25_prediction = pm25_model.predict(test_data[pm25_features])
    weather_prediction = weather_model.predict(test_data[weather_features])

    predictions = pd.DataFrame({
        "target_time": test_data["target_time"],
        "actual": y_test,
        "baseline": test_data["pm2_5"],
        "pm25": pm25_prediction,
        "pm25_weather": weather_prediction,
    })

    output = Path(f"{settings.OUTPUT_DIR}/pm25_predictions.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(output, index=False)
    return {
        "train_samples": len(train_data),
        "test_samples": len(test_data),
        "baseline_mae": mean_absolute_error(y_test, test_data["pm2_5"]),
        "pm25_mae": mean_absolute_error(
            y_test, pm25_model.predict(test_data[pm25_features])
        ),
        "pm25_weather_mae": mean_absolute_error(
            y_test, weather_model.predict(test_data[weather_features])
        ),
    }