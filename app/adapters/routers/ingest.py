from __future__ import annotations

from typing import List

from fastapi import APIRouter, HTTPException

from app.adapters import container
from app.adapters.schemas import IngestPoint, IngestResponse

router = APIRouter(prefix="/ingest", tags=["Ingestão"])


@router.post(
    "",
    response_model=IngestResponse,
    summary="Envia métricas de uma aplicação",
    description=(
        "Insere pontos no banco. Cada ponto é armazenado como `{app}.{metric}` — "
        "ex.: `pagamentos.latency_ms`. "
        "Após enviar ao menos 3 pontos nos últimos 10 min, use `GET /forecast/alert` "
        "para obter a previsão e avaliação de alerta."
    ),
)
def ingest(points: List[IngestPoint]) -> IngestResponse:
    if not points:
        raise HTTPException(status_code=422, detail="Lista de pontos vazia.")
    rows = [(p.app, p.metric, p.value, p.timestamp) for p in points]
    container.repo.write_metrics(rows)
    return IngestResponse(inserted=len(rows), metrics=[p.metric_key for p in points])
