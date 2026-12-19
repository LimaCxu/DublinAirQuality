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
    linear_path = output_dir / "pollutant_forecast_2026.csv"
    forest_path = output_dir / "pollutant_forecast_2026_randomforest.csv"

    if not linear_path.is_file() or not forest_path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "cannot find prediction file")

    linear = pd.read_csv(linear_path)
    forest = pd.read_csv(forest_path)

    linear["time"] = pd.to_datetime(linear["time"], utc=True)
    forest["time"] = pd.to_datetime(forest["time"], utc=True)
    linear = linear.set_index("time")
    forest = forest.set_index("time").filter(regex=r"_predict$")
    forest = forest.rename(columns=lambda col: col.removesuffix("_predict") + "_rf")
    data = linear.join(forest, how="inner", validate="one_to_one").sort_index()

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

    axes = fig.subplots(3, 2, sharex=False)

    for ax, (name, title) in zip(axes.flat, pollutants.items()):
        actual_col = f"{name}_26_actual"
        linear_col = f"{name}_predict"
        forest_col = f"{name}_rf"

        columns = [actual_col, linear_col, forest_col]

        if not all(col in data.columns for col in columns):
            ax.set_title(f"{title} — no comparison data")
            continue

        paired = data[columns].dropna()

        if paired.empty:
            ax.set_title(f"{title} — no matching observations")
            continue

        linear_mae = (
            paired[actual_col] - paired[linear_col]
        ).abs().mean()

        forest_mae = (
            paired[actual_col] - paired[forest_col]
        ).abs().mean()

        bars = ax.barh(
            ["Linear regression", "Random forest"],
            [linear_mae, forest_mae],
            color=["#D94E00", "#007A5E"],
        )

        ax.bar_label(bars, fmt="%.2f", padding=4)

        ax.set_xlim(
            0, max(linear_mae, forest_mae, 0.01) * 1.2
        )

        ax.set_title(f"{title} · {len(paired):,} hours")
        ax.grid(axis="x", alpha=0.25)
        ax.set_axisbelow(True)

    fig.suptitle(
        "Dublin air pollution, 2026: Linear Regression vs Random Forest"
    )

    fig.supxlabel("Mean Absolute Error (MAE)")
    fig.supylabel("Prediction Model")

    output = output_dir / "pollutant_comparison_2026.png"

    fig.savefig(output, dpi=150)

    return {"path": str(output)}