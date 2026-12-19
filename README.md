## 1. Project Overview
Air quality plays an important role in people’s lives. It is an important environment factor to
affect urban residents’ health and daily life. The air quality is not only affected by traffic and
human activities but also temperature, humidity, wind speed and rainfall meteorological
conditions. In this project, I will analyze Dublin air the relationship between air quality and
meteorological conditions. This project will combine air quality with meteorological conditions
in one system, and then analyzing historical data to identify trends. This project will use 2025
datasets to train machine learning and AI technology to predict air pollutant concentrations
future air quality and evaluate model performance using the 2026 datasets, which will help
residents to understand local air quality.
## 2. Requirements
- Python 3.13 or later
- uv
- Docker and Docker Compose
## 3. Project Structure

```text
DublinAirQuality/
├── main.py
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
├── .env example
├── README.md
├── resultImg/
├── results/
│   └── outputs/
└── src/
    ├── analysis/
    │   ├── algorithms.py
    │   ├── graph.py
    │   └── year_25_forecast.py
    ├── storage/
    │   ├── store_nosql.py
    │   └── store_sql.py
    └── utils/
        ├── config.py
        ├── deps.py
        ├── mongoDB.py
        ├── pipeline.py
        ├── postgre_crud.py
        ├── postgresql.py
        └── sql_model.py
```
## 4. Development Process
1. Stroe dataset: 2025~2026 dataset in MongoDB
2. Clean data and store in PostgreSQL
3. Pair each hourly record with the reading exactly one hour later. Use the 2025 samples for training and the available 2026 samples for testing.<br>

Method	Test MAE (µg/m³)<br>
Persistence baseline (next hour = current PM2.5)	1.4146<br>
Linear regression: current PM2.5 only	1.4129<br>
Linear regression: current PM2.5 + weather	1.4136<br>

4. Using 2025 data to forecast 2026 data and compare the predictions against the observed 2026 data. <br>
### Core Logic
- **Reading data:** Getting cleaned hourly data from PostgreSQL and convert the data into DataFrame.
- **Prepare Weather data:** Processing wind direction data and add two columns to DataFrame, then split the data into two datasets: 2025 and 2026. Using median to fill in missing values.
- **Training and Forecast:** I train a linear regression model for each pollutant.
- **Compare absolute error:** For each pollutant, I compare two methods in 2026. The baseline uses the 2025 mean value as prediction. MAE is calculated for both approaches for the same hours.
- **Saving and Output:** Saving the results to a CSV file and then show results in a line chart to compare prediction result with actual 2026 data.
## 5. How to Run
### 5.1 Run with Docker Compose
Run the following command from the project folder:
```bash
docker compose up -d --build
```
Check the service status:
```bash
docker compose ps
```
The application includes four services:

| Service | Address |
|---|---|
| FastAPI Swagger UI | http://localhost:8000/docs |
| Dagster UI | http://localhost:3000 |
| MongoDB | localhost:27017 |
| PostgreSQL | localhost:5432 |

To stop the application:

```bash
docker compose down
```
Database records are kept in Docker volumes.
### 5.2 Database Initialization

No manual database setup is required when using Docker
Compose with new database volumes.

- PostgreSQL automatically creates the `dublin_air_quality`
  database during the first startup.
- FastAPI uses SQLAlchemy to create the `cleaned_hourly_data`
  table if it does not exist.
- MongoDB automatically creates the database and collections
  when data is first inserted.

The MongoDB collections are:

- `air_quality_hourly`
- `meteorology_hourly`

Both databases are initially empty.

To collect and process data, run the Dagster workflow
described in Section 6.1.

Docker volumes keep existing database records when
containers are stopped or recreated.
## 6. Data Collection and Workflow
### 6.1 Dagster Pipeline
1. Open http://localhost:3000.
2. Select the `dublin_air_quality_source` job.
3. Open Launchpad.
4. Enter the following configuration.
5. Click Launch Run.
For the first run, include data from both 2025 and 2026.
```yaml
resources:
  source:
    config:
      api_url: "http://localhost:8000"
      start_date: "2025-01-01"
      end_date: "2026-12-01"
```
The workflow contains six assets:
| Asset | Function |
|---|---|
| air_quality_raw | Collect air quality records |
| weather_raw | Collect weather records |
| cleaned_hourly_data | Match and combine hourly records |
| forecast_2026_csv | Run linear regression |
| forecast_2026_random_forest_csv | Run random forest |
| comparison_2026_png | Generate the MAE comparison chart |
For repeated testing, a shorter date range can be used
when both years of data are already available in the database.
### 6.2 FastAPI Endpoints

Open http://localhost:8000/docs to test individual endpoints.

| Method | Endpoint | Function |
|---|---|---|
| POST | `/load-training` | Prepare training and testing samples |
| POST | `/training` | Run next-hour PM2.5 prediction |
| POST | `/save-pm25-figure` | Generate the PM2.5 line chart |
| POST | `/forecast-2026` | Run linear regression |
| POST | `/forecast-2026-random-forest` | Run random forest |
| POST | `/save-2026-figure` | Generate the MAE comparison chart |

After collecting and processing the data, run `/training`
followed by `/save-pm25-figure` to generate the first
experiment results.

The second experiment is included in the Dagster workflow.
## 7. Experiments and Results

### 7.1 Next-Hour PM2.5 Prediction

The first experiment examined whether adding weather
variables could improve next-hour PM2.5 predictions.

- Training data: 2025 (8,078 samples)
- Testing data: 2026 (7,851 samples)
- Evaluation metric: Mean Absolute Error (MAE)

| Method | Test MAE (µg/m³) |
|---|---:|
| Persistence baseline | 1.4147 |
| Linear regression with PM2.5 only | 1.4129 |
| Linear regression with PM2.5 and weather | 1.4136 |

Adding weather variables did not reduce the prediction error.
### 7.2 Weather-Based Pollutant Estimation

The second experiment used hourly weather observations
to estimate six pollutant concentrations.

Linear regression and random forest were compared with
the mean concentration of each pollutant in 2025.

| Pollutant | Baseline | Linear Regression | Random Forest |
|---|---:|---:|---:|
| NO2 | 15.9026 | 14.3546 | 14.5624 |
| O3 | 15.8357 | 14.0921 | 13.2842 |
| PM1 | 3.3901 | 3.0541 | 2.9740 |
| PM2.5 | 4.1511 | 3.8322 | 3.7884 |
| PM4 | 4.9875 | 4.6269 | 4.5459 |
| PM10 | 7.7363 | 7.3072 | 7.2015 |

Random forest achieved lower MAE values for five
of the six pollutants.
## 8. Output Files

All generated files are saved in `results/outputs/`.

| File | Description |
|---|---|
| `pm25_predictions.csv` | Next-hour PM2.5 predictions |
| `pm25_forecasts.png` | Observed and predicted PM2.5 chart |
| `pollutant_forecast_2026.csv` | Linear regression results |
| `pollutant_forecast_2026_randomforest.csv` | Random forest results |
| `pollutant_comparison_2026.png` | MAE comparison for six pollutants |
### PM2.5 Prediction Results

![PM2.5 Forecast](resultImg/pm25_forecasts.png)

### Model Comparison

![Model Comparison](resultImg/pollutant_comparison_2026.png)