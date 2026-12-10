import pandas as pd
import numpy as np
from pathlib import Path
from datetime import UTC, timedelta

from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils import deps
from src.utils.sql_model import CleanedHourlyData
from src.utils.postgre_crud import DBCRUD
from src.utils.config import settings

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.ensemble import RandomForestRegressor

router = APIRouter()


def random_forest():
    return RandomForestRegressor(
        n_estimators=200, min_samples_leaf=5, random_state=42, n_jobs=-1
    )


@router.post("/forecast-2026")
async def forecast_2026(*, db: AsyncSession = Depends(deps.get_db)):
    return await run_forecast_2026(db, LinearRegression, "pollutant_forecast_2026.csv")


@router.post("/forecast-2026-random-forest")
async def forecast_2026_random_forest(*, db: AsyncSession = Depends(deps.get_db)):
    return await run_forecast_2026(
        db, random_forest, "pollutant_forecast_2026_randomforest.csv"
    )


async def run_forecast_2026(db, model_type, fileurl):
    crud = DBCRUD(db, CleanedHourlyData)
    rows = await crud.get_all()
    if not rows:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "source data is empty")
    weather_items = [
        "temperature_2m",
        "relative_humidity_2m",
        "wind_speed_10m",
        "wind_direction_10m",
        "precipitation",
        "pressure_msl",
    ]

    pollution_items = ["no2", "o3", "pm1", "pm2_5", "pm4", "pm10"]
    items = weather_items + pollution_items

    records = []
    for row in rows:
        record = {"time": pd.to_datetime(row.datetime_utc, utc=True)}
        for name in items:
            record[name] = getattr(row, name)
        records.append(record)
    data = pd.DataFrame(records)
    # wind
    angle = np.deg2rad(pd.to_numeric(data["wind_direction_10m"]))
    data["wind_sin"] = np.sin(angle)
    data["wind_cos"] = np.cos(angle)
    train_25 = data.loc[data["time"].dt.year == 2025]
    test_26 = data.loc[data["time"].dt.year == 2026]
    if train_25.empty or test_26.empty:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "2025 data and 2026 data are necessary")
    features = weather_items + ["wind_sin", "wind_cos"]
    # fill missing value
    medians = train_25[features].median().dropna()

    x_train = train_25[features].fillna(medians)
    x_2026 = test_26[features].fillna(medians)
    x_time = test_26[["time"]]

    metrics = {}
    for name in pollution_items:
        valid = train_25[name].notna()
        if not valid.any():
            continue

        y_train = train_25.loc[valid, name]
        model = model_type().fit(x_train.loc[valid], y_train)

        prediction_col = f"{name}_predict"
        x_time[prediction_col] = model.predict(x_2026)
        x_time[f"{name}_26_actual"] = test_26[name]

        test_valid = test_26[name].notna()
        y_26_train = test_26.loc[test_valid, name]
        y_predicted = x_time.loc[test_valid, prediction_col]

        metrics[name] = {
            "evaluated_hours": len(y_26_train),
            "baseline_mae": (
                float((y_26_train - y_train.mean()).abs().mean())
                if not y_26_train.empty
                else None
            ),
            "model_mae": (
                float(mean_absolute_error(y_26_train, y_predicted))
                if not y_26_train.empty
                else None
            ),
        }
    output = Path(settings.OUTPUT_DIR) / fileurl
    output.parent.mkdir(parents=True, exist_ok=True)
    x_time.to_csv(output, index=False)

    return {
        "length": len(x_time),
        "metrics": metrics,
        "path": str(output),
    }
