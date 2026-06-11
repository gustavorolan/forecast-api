from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.adapters import container
from app.adapters.routers import forecast, ingest
from app.infrastructure.toto_forecaster import TotoModelForecaster
from app.use_cases.alert_metric import AlertMetricUseCase
from app.use_cases.forecast_series import ForecastSeriesUseCase


@asynccontextmanager
async def lifespan(_app: FastAPI):
    forecaster = TotoModelForecaster()
    container.forecast_uc = ForecastSeriesUseCase(forecaster=forecaster)
    container.alert_uc = AlertMetricUseCase(repo=container.repo, forecaster=forecaster)
    yield


app = FastAPI(
    title="TOTO Forecast API",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(ingest.router)
app.include_router(forecast.router)


@app.get("/health", tags=["Sistema"])
def health() -> dict:
    return {"status": "ok"}

