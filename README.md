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
## 2. Project structure
## 3. Development Process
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
## How to Run
```
uv run uvicorn main:app --reload
# Run dagster webserver
uv run dagster dev -m src.utils.pipeline
# add launchpad
# start_date: "2026-01-01"
# end_date: "2026-01-02"
```