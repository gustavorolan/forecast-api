from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.adapters import container
from app.adapters.schemas import MetricRow

router = APIRouter(prefix="/metrics", tags=["Métricas"])


@router.get("", summary="Lista métricas internas (seed)")
def list_metrics() -> dict:
    return {"metrics": container.repo.list_metrics(app_name=None)}


@router.get("/apps", summary="Lista aplicações que enviaram métricas via /ingest")
def list_apps() -> dict:
    return {"apps": container.repo.list_apps()}


@router.get("/apps/{app_name}", summary="Lista métricas disponíveis de uma aplicação")
def list_app_metrics(app_name: str) -> dict:
    metrics = container.repo.list_metrics(app_name=app_name)
    if not metrics:
        raise HTTPException(status_code=404, detail=f"Nenhuma métrica encontrada para app '{app_name}'.")
    return {"app": app_name, "metrics": metrics}


@router.get(
    "/{metric_name}/last10",
    response_model=List[MetricRow],
    summary="Últimos 10 minutos de uma métrica",
)
def get_last10(
    metric_name: str,
    app: Optional[str] = Query(default=None, description="Nome da aplicação. Omitir para métricas internas."),
) -> List[MetricRow]:
    points = container.repo.get_last_10_minutes(metric_name, app_name=app)
    if not points:
        detail = f"Nenhum dado nos últimos 10 min para '{metric_name}'"
        detail += f" (app: {app})" if app else " (métrica interna)"
        raise HTTPException(status_code=404, detail=detail + ".")
    return [MetricRow(value=p.value, recorded_at=p.recorded_at) for p in points]
