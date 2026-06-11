from __future__ import annotations

from app.domain.forecast import ForecastResult
from app.use_cases.ports import Forecaster


class ForecastSeriesUseCase:
    def __init__(self, forecaster: Forecaster) -> None:
        self._forecaster = forecaster

    def execute(
        self,
        series: list[float],
        horizon: int,
        quantiles: list[float],
        interval_seconds: int = 30,
    ) -> ForecastResult:
        return self._forecaster.forecast(series, horizon, quantiles, interval_seconds)
