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
Stroe dataset: 2025~2026 dataset in MongoDB
Clean data and store in PostgreSQL
Pair each hourly record with the reading exactly one hour later. Use the 2025 samples for training and the available 2026 samples for testing.

Method	Test MAE (µg/m³)
Persistence baseline (next hour = current PM2.5)	1.4146
Linear regression: current PM2.5 only	1.4129
Linear regression: current PM2.5 + weather	1.4136