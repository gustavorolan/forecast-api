from __future__ import annotations

import datetime as dt

from app.adapters.schemas import ForecastResponse
from app.domain.forecast import ForecastResult
from app.infrastructure.config import MODEL_NAME


def to_forecast_response(
    result: ForecastResult,
    base_time: dt.datetime | None = None,
    step_seconds: int = 30,
) -> ForecastResponse:
    if base_time is None:
        base_time = dt.datetime.utcnow()
    forecast_at = [
        (base_time + dt.timedelta(seconds=step_seconds * (i + 1))).strftime("%Y-%m-%d %H:%M:%S UTC")
        for i in range(result.horizon)
    ]
    return ForecastResponse(
        model=MODEL_NAME,
        horizon=result.horizon,
        covers_minutes=round(step_seconds * result.horizon / 60, 1),
        forecast_at=forecast_at,
        mean=result.mean,
        quantiles=result.quantiles,
    )
