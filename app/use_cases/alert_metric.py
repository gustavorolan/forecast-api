from __future__ import annotations

import statistics
from dataclasses import dataclass

from app.domain.forecast import ForecastResult
from app.use_cases.ports import Forecaster, MetricsRepository


@dataclass
class AlertResult:
    metric: str
    threshold: float
    baseline_mean: float
    baseline_std: float
    current_value: float
    series_length: int
    last_observed_at: str
    forecast: ForecastResult
    alert: bool
    alert_reason: str | None


class AlertMetricUseCase:
    def __init__(
        self,
        repo: MetricsRepository,
        forecaster: Forecaster,
    ) -> None:
        self._repo = repo
        self._forecaster = forecaster

    def execute(
        self,
        metric: str,
        horizon: int,
        quantiles: list[float],
        interval_seconds: int = 30,
        threshold_override: float | None = None,
        app_name: str | None = None,
        sigma_multiplier: float = 3.0,
    ) -> AlertResult:
        points = self._repo.get_last_10_minutes(metric, app_name)

        if not points:
            raise LookupError(
                f"Sem dados para '{metric}'. "
                f"Métricas disponíveis: {self._repo.list_metrics()}"
            )
        if len(points) < 3:
            raise ValueError("Menos de 3 pontos — série muito curta para forecast.")

        series = [p.value for p in points]

        # Baseline: primeiros 70% da série (região estável antes de eventos recentes)
        baseline_n = max(3, int(len(series) * 0.70))
        baseline = series[:baseline_n]
        baseline_mean = statistics.mean(baseline)
        baseline_std = statistics.stdev(baseline) if len(baseline) > 1 else 0.0

        if threshold_override is not None:
            threshold = threshold_override
            threshold_label = f"threshold manual {threshold:.4f}"
        else:
            threshold = baseline_mean + sigma_multiplier * baseline_std
            threshold_label = f"baseline {baseline_mean:.4f} + {sigma_multiplier}σ ({threshold:.4f})"

        result = self._forecaster.forecast(series, horizon, quantiles, interval_seconds)

        current_value = series[-1]
        alert = False
        alert_reason: str | None = None

        max_mean = max(result.mean)
        if max_mean > threshold:
            alert = True
            alert_reason = (
                f"Previsão ACIMA do padrão histórico: "
                f"máx previsto {max_mean:.4f} > {threshold_label}."
            )
        elif current_value > threshold:
            alert = True
            alert_reason = (
                f"Valor atual {current_value:.4f} excede o padrão histórico ({threshold_label}) "
                f"com previsão de continuidade."
            )

        return AlertResult(
            metric=metric,
            threshold=threshold,
            baseline_mean=baseline_mean,
            baseline_std=baseline_std,
            current_value=current_value,
            series_length=len(series),
            last_observed_at=points[-1].recorded_at,
            forecast=result,
            alert=alert,
            alert_reason=alert_reason,
        )
