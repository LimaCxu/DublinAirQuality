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