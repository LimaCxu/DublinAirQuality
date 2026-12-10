import dagster as dg
import httpx
from datetime import date, timedelta


class FastApiSource(dg.ConfigurableResource):
    api_url: str = "http://localhost:8000"
    start_date: str
    end_date: str

    def post(self, path: str, params: dict | None = None):
        response = httpx.post(f"{self.api_url}{path}", params=params, timeout=300)
        response.raise_for_status()
        return response.json()


@dg.asset
def air_quality_raw(source: FastApiSource):
    end = date.fromisoformat(source.end_date) + timedelta(days=1)
    result = source.post(
        "/air-quality",
        {
            "start": source.start_date,
            "end": end.isoformat(),
        },
    )
    return dg.MaterializeResult(metadata={"received": result["received"]})


@dg.asset
def weather_raw(source: FastApiSource):
    result = source.post(
        "/save-meteorology",
        {
            "start": source.start_date,
            "end": source.end_date,
        },
    )
    return dg.MaterializeResult(metadata={"received": result["received"]})


@dg.asset(deps=[air_quality_raw, weather_raw])
def cleaned_hourly_data(source: FastApiSource):
    result = source.post("/save-cleaned-data")

    if result["matched"] == 0:
        raise dg.Failure("No air quality hours matched the weather data.")

    return {
        "matched": result["matched"],
        "inserted": result["inserted"],
    }


@dg.asset(deps=[cleaned_hourly_data])
def forecast_2026_csv(source: FastApiSource):
    result = source.post("/forecast-2026")
    return {"path": result["path"]}


@dg.asset(deps=[cleaned_hourly_data])
def forecast_2026_random_forest_csv(source: FastApiSource):
    result = source.post("/forecast-2026-random-forest")
    return {"path": result["path"]}


@dg.asset(deps=[forecast_2026_csv, forecast_2026_random_forest_csv])
def comparison_2026_png(source: FastApiSource):
    result = source.post("/save-2026-figure")
    return {"path": result["path"]}


defs = dg.Definitions(
    assets=[
        air_quality_raw,
        weather_raw,
        cleaned_hourly_data,
        forecast_2026_csv,
        forecast_2026_random_forest_csv,
        comparison_2026_png,
    ],
    jobs=[dg.define_asset_job("dublin_air_quality_source")],
    resources={"source": FastApiSource.configure_at_launch()},
)
