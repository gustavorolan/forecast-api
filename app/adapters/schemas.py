from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ForecastRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "examples": [
            {
                "summary": "CPU em alta (alerta esperado)",
                "value": {
                    "series": [45, 50, 58, 65, 72, 76, 79, 82, 85, 88],
                    "horizon": 20,
                    "interval_seconds": 30,
                    "quantiles": [0.1, 0.5, 0.9],
                },
            },
            {
                "summary": "Série estável (sem alerta)",
                "value": {
                    "series": [10, 11, 10, 12, 11, 10, 11],
                    "horizon": 5,
                    "interval_seconds": 60,
                },
            },
            {
                "summary": "Taxa de erro crescente",
                "value": {
                    "series": [0.01, 0.012, 0.015, 0.018, 0.022, 0.028, 0.034],
                    "horizon": 10,
                    "interval_seconds": 30,
                    "quantiles": [0.05, 0.5, 0.95],
                },
            },
            {
                "summary": "Latência de banco subindo",
                "value": {
                    "series": [50, 55, 62, 74, 95, 130, 165, 190],
                    "horizon": 12,
                    "interval_seconds": 30,
                    "quantiles": [0.1, 0.5, 0.9],
                },
            },
        ]
    })

    series: List[float] = Field(..., description="Série temporal univariada (valores ordenados).")
    horizon: int = Field(..., gt=0, le=512, description="Número de passos a prever (1..512).")
    interval_seconds: int = Field(
        default=30, gt=0,
        description="Intervalo entre pontos em segundos. Usado para calcular os timestamps da previsão.",
    )
    quantiles: Optional[List[float]] = Field(
        default=None,
        description="Quantis (ex.: [0.1, 0.5, 0.9]). Default: p10/p50/p90.",
    )

    @field_validator("series")
    @classmethod
    def _series_min_len(cls, v: List[float]) -> List[float]:
        if len(v) < 3:
            raise ValueError("series precisa ter pelo menos 3 pontos.")
        return v

    @field_validator("quantiles")
    @classmethod
    def _valid_quantiles(cls, v: Optional[List[float]]) -> Optional[List[float]]:
        if v is None:
            return v
        if not v:
            raise ValueError("quantiles não pode ser lista vazia.")
        for q in v:
            if not 0.0 < q < 1.0:
                raise ValueError(f"quantil inválido: {q} (precisa estar em (0,1)).")
        return v


class ForecastResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "model": "Datadog/Toto-Open-Base-1.0 (mock)",
            "horizon": 5,
            "covers_minutes": 2.5,
            "forecast_at": [
                "2026-05-30 14:01:00 UTC",
                "2026-05-30 14:01:30 UTC",
                "2026-05-30 14:02:00 UTC",
                "2026-05-30 14:02:30 UTC",
                "2026-05-30 14:03:00 UTC",
            ],
            "mean": [89.2, 91.4, 93.6, 95.8, 98.0],
            "quantiles": {
                "p10": [82.1, 83.2, 84.0, 84.9, 85.7],
                "p50": [89.2, 91.4, 93.6, 95.8, 98.0],
                "p90": [96.3, 99.6, 103.2, 106.7, 110.3],
            },
        }
    })

    model: str
    horizon: int
    covers_minutes: float
    forecast_at: List[str]
    mean: List[float]
    quantiles: Dict[str, List[float]]


class MetricRow(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"value": 83.5, "recorded_at": "2026-05-30 14:00:00"}
    })

    value: float
    recorded_at: str


class AlertResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "metric": "cpu_usage",
            "threshold": 80.0,
            "current_value": 85.3,
            "series_length": 20,
            "forecast": {
                "model": "Datadog/Toto-Open-Base-1.0 (mock)",
                "horizon": 20,
                "covers_minutes": 10.0,
                "forecast_at": ["2026-05-30 14:01:00 UTC", "..."],
                "mean": [87.1, 89.3, 91.5, 93.7, 95.9],
                "quantiles": {
                    "p10": [80.2, 81.4, 82.0, 82.8, 83.5],
                    "p50": [87.1, 89.3, 91.5, 93.7, 95.9],
                    "p90": [94.0, 97.2, 101.0, 104.6, 108.3],
                },
            },
            "covers_minutes": 10.0,
            "forecast_until": "2026-05-30 14:11:00 UTC",
            "alert": True,
            "alert_reason": "Previsão ACIMA do threshold: máx previsto 95.9 > 80.0.",
        }
    })

    metric: str
    threshold: float
    current_value: float
    series_length: int
    covers_minutes: float = Field(..., description="Duração total da previsão em minutos.")
    forecast_until: str = Field(..., description="Timestamp do último passo previsto.")
    forecast: ForecastResponse
    alert: bool
    alert_reason: Optional[str]


# ---- Ingestão de métricas externas ----

class IngestPoint(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "examples": [
            {
                "summary": "Batch de uma aplicação",
                "value": [
                    {"app": "pagamentos", "metric": "latency_ms", "value": 320.5},
                    {"app": "pagamentos", "metric": "error_rate", "value": 0.012},
                    {"app": "pagamentos", "metric": "cpu_usage", "value": 74.3, "timestamp": "2026-05-30T14:00:00"},
                ],
            }
        ]
    })

    app: str = Field(..., description="Nome da aplicação. Ex: pagamentos, auth-service, worker-relatorio")
    metric: str = Field(..., description="Nome da métrica. Ex: latency_ms, cpu_usage, error_rate")
    value: float = Field(..., description="Valor medido neste instante.")
    timestamp: Optional[str] = Field(
        default=None,
        description="Timestamp ISO 8601 do ponto. Se omitido, usa o horário atual do servidor.",
    )

    @property
    def metric_key(self) -> str:
        """Chave composta usada no banco: '{app}.{metric}'."""
        return f"{self.app}.{self.metric}"


class IngestResponse(BaseModel):
    inserted: int = Field(..., description="Número de pontos inseridos.")
    metrics: List[str] = Field(..., description="Chaves compostas inseridas (app.metric).")
