from __future__ import annotations

from app.adapters.timescale_repo import TimescaleMetricsRepository
from app.infrastructure.config import DATABASE_URL
from app.use_cases.alert_metric import AlertMetricUseCase
from app.use_cases.forecast_series import ForecastSeriesUseCase

# Inicializado no lifespan de main.py
repo: TimescaleMetricsRepository = TimescaleMetricsRepository(DATABASE_URL)
forecast_uc: ForecastSeriesUseCase | None = None
alert_uc: AlertMetricUseCase | None = None
