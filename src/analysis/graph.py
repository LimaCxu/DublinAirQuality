from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

import pandas as pd
from fastapi import APIRouter, HTTPException, status
from src.utils.config import settings

router = APIRouter()


@router.post("/save-pm25-figure")
def save_pm25_figure():
    output_dir = Path(settings.OUTPUT_DIR)
    csv_path = output_dir / "pm25_predictions.csv"

    if not csv_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="cannot find prediction file",
        )
    predictions = pd.read_csv(csv_path)
    if predictions.empty:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="prediction file is empty",
        )
    predictions["target_time"] = pd.to_datetime(predictions["target_time"], utc=True)
    predictions = predictions.sort_values("target_time")
    start = predictions["target_time"].iloc[0]
    week = predictions[predictions["target_time"] < start + pd.Timedelta(days=7)]
    fig = Figure(figsize=(10, 4), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.subplots()

    labels = {
        "actual": "Observed",
        "baseline": "Baseline",
        "pm25": "PM2.5 only",
        "pm25_weather": "PM2.5 + weather",
    }

    for column, label in labels.items():
        ax.plot(week["target_time"], week[column], label=label)

    ax.set(
        title="Dublin PM2.5: one-hour-ahead forecasts",
        xlabel="Target time (UTC)",
        ylabel="PM2.5",
    )
    ax.legend()

    output = output_dir / "pm25_forecasts.png"
    fig.savefig(output, dpi=150)

    return {"path": str(output), "points": len(week)}


@router.post("/save-2026-figure")
def save_2026_figure():
    output_dir = Path(settings.OUTPUT_DIR)
    csv_path = output_dir / "pollutant_forecast_2026.csv"

    if not csv_path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "cannot find prediction file")

    data = pd.read_csv(csv_path)
    data["time"] = pd.to_datetime(data["time"], utc=True)
    data = data.set_index("time").sort_index()

    pollutants = {
        "no2": "NO₂",
        "o3": "O₃",
        "pm1": "PM1",
        "pm2_5": "PM2.5",
        "pm4": "PM4",
        "pm10": "PM10",
    }

    fig = Figure(figsize=(13, 9), layout="constrained")
    FigureCanvasAgg(fig)
    axes = fig.subplots(3, 2, sharex=True)

    for ax, (name, title) in zip(axes.flat, pollutants.items()):
        actual_col = f"{name}_26_actual"
        predict_col = f"{name}_predict"

        if actual_col not in data or predict_col not in data:
            ax.set_title(f"{title} — no comparison data")
            continue

        daily = data[[actual_col, predict_col]].dropna().resample("D").mean()

        ax.plot(
            daily.index,
            daily[actual_col],
            color="#005AB5",
            linewidth=2.2,
            label="Actual",
        )
        ax.plot(
            daily.index,
            daily[predict_col],
            color="#D94E00",
            linewidth=2.0,
            linestyle="--",
            label="Predicted",
        )
        ax.set_title(title)
        ax.legend()
        ax.grid(alpha=0.25)

    fig.suptitle("Dublin air pollution, 2026: Actual vs predicted")
    fig.supxlabel("Date (UTC)")
    fig.supylabel("Daily mean concentration")

    output = output_dir / "pollutant_comparison_2026.png"
    fig.savefig(output, dpi=150)

    return {"path": str(output)}
