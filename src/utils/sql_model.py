from sqlalchemy import Column, DateTime, Float, Integer, Identity, String, UniqueConstraint

from src.utils.postgresql import Base


class CleanedHourlyData(Base):
    __tablename__ = "cleaned_hourly_data"

    id = Column(Integer, Identity(), primary_key=True)
    datetime_utc = Column(DateTime(timezone=True), primary_key=True)

    # air quality
    monitor = Column(String(64), nullable=False)
    no2 = Column(Float, nullable=True)
    o3 = Column(Float, nullable=True)
    pm1 = Column(Float, nullable=True)
    pm2_5 = Column(Float, nullable=True)
    pm4 = Column(Float, nullable=True)
    pm10 = Column(Float, nullable=True)

    # meteorology
    temperature_2m = Column(Float, nullable=True)
    relative_humidity_2m = Column(Float, nullable=True)
    wind_speed_10m = Column(Float, nullable=True)
    wind_direction_10m = Column(Float, nullable=True)
    precipitation = Column(Float, nullable=True)
    pressure_msl = Column(Float, nullable=True)

    __table_args__ = (
        UniqueConstraint("monitor", "datetime_utc", name="uq_monitor_hour"),
    )