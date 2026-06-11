from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.entities import MetricPoint
from app.domain.forecast import ForecastResult


class MetricsRepository(ABC):
    @abstractmethod
    def get_last_10_minutes(self, metric_name: str, app_name: str | None = None) -> list[MetricPoint]: ...

    @abstractmethod
    def list_metrics(self, app_name: str | None = None) -> list[str]: ...

    @abstractmethod
    def list_apps(self) -> list[str]: ...

    @abstractmethod
    def write_metrics(self, points: list[tuple[str | None, str, float, str | None]]) -> None:
        """Insere pontos no banco. Cada tupla: (app_name, metric_name, value, iso_timestamp_ou_none)."""
        ...


class Forecaster(ABC):
    @abstractmethod
    def forecast(
        self,
        series: list[float],
        horizon: int,
        quantiles: list[float],
        interval_seconds: int = 30,
    ) -> ForecastResult: ...
