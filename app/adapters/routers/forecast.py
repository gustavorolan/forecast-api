from __future__ import annotations

import datetime as dt
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.adapters import container
from app.adapters.formatters import to_forecast_response
from app.infrastructure.config import ALERT_STEP_SECONDS, DEFAULT_QUANTILES, DEFAULT_SIGMA

router = APIRouter(prefix="/forecast", tags=["Forecast"])


class MetricForecastResult(BaseModel):
    metric: str
    current_value: float
    threshold: Optional[float] = Field(None, description="Threshold dinâmico: baseline_mean + sigma*std. Ou threshold_override se fornecido.")
    baseline_mean: Optional[float] = Field(None, description="Média dos primeiros 70% da série histórica.")
    baseline_std: Optional[float] = Field(None, description="Desvio padrão dos primeiros 70% da série histórica.")
    alert: bool
    alert_reason: Optional[str]
    covers_minutes: float
    forecast_until: str
    mean: list[float]
    quantiles: dict[str, list[float]]


class AppForecastResponse(BaseModel):
    app: str
    horizon_minutes: int
    forecasted_at: str
    metrics: list[MetricForecastResult]
    errors: dict[str, str] = Field(default_factory=dict, description="Metricas que falharam.")


@router.get(
    "/{app_name}",
    response_model=AppForecastResponse,
    summary="Previsao de todas as metricas de uma aplicacao",
    description=(
        "Le os dados do banco (enviados via `POST /ingest`) e executa o forecast TOTO "
        "para **todas as metricas** da aplicacao.\n\n"
        "Retorna, por metrica: valores previstos, quantis e se vai gerar alerta.\n\n"
        "`threshold` e aplicado a metricas sem threshold configurado no sistema."
    ),
)
def forecast_app(
    app_name: str,
    horizon_minutes: int = Query(default=10, gt=0, le=120, description="Minutos a prever (1-120)."),
    threshold: Optional[float] = Query(default=None, description="Threshold fixo (override). Se omitido, usa detecção automática por padrão histórico."),
    sigma: float = Query(default=DEFAULT_SIGMA, gt=0.0, description="Sensibilidade: nº de desvios-padrão acima da baseline para gerar alerta (padrão 3.0)."),
    quantiles: str = Query(default="0.1,0.5,0.9", description="Quantis separados por virgula."),
) -> AppForecastResponse:
    metrics = container.repo.list_metrics(app_name=app_name)
    if not metrics:
        raise HTTPException(
            status_code=404,
            detail=f"Nenhuma metrica encontrada para app '{app_name}'. Envie dados via POST /ingest primeiro.",
        )

    steps = max(3, round(horizon_minutes * 60 / ALERT_STEP_SECONDS))
    qs = [float(q) for q in quantiles.split(",")]
    results: list[MetricForecastResult] = []
    errors: dict[str, str] = {}

    for metric_name in metrics:
        try:
            result = container.alert_uc.execute(
                metric_name, steps, qs, ALERT_STEP_SECONDS,
                threshold_override=threshold, app_name=app_name,
                sigma_multiplier=sigma,
            )
            base_time = dt.datetime.strptime(result.last_observed_at, "%Y-%m-%d %H:%M:%S")
            fr = to_forecast_response(result.forecast, base_time=base_time, step_seconds=ALERT_STEP_SECONDS)
            results.append(MetricForecastResult(
                metric=metric_name,
                current_value=result.current_value,
                threshold=result.threshold,
                baseline_mean=round(result.baseline_mean, 4),
                baseline_std=round(result.baseline_std, 4),
                alert=result.alert,
                alert_reason=result.alert_reason,
                covers_minutes=fr.covers_minutes,
                forecast_until=fr.forecast_at[-1],
                mean=fr.mean,
                quantiles=fr.quantiles,
            ))
        except (LookupError, ValueError) as exc:
            errors[metric_name] = str(exc)

    return AppForecastResponse(
        app=app_name,
        horizon_minutes=horizon_minutes,
        forecasted_at=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        metrics=results,
        errors=errors,
    )
