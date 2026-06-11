"""
Seed script: aguarda o TimescaleDB ficar pronto e insere 6 horas
de dados mockados (720 pontos @ 30s) para 6 métricas.

Padrão de cada série:
  base + ciclo_horário + ciclo_curto + spike_gradual_nos_últimos_15%

O spike começa ~54 min atrás, então os últimos 10 min de query
estão bem dentro da zona de alerta — ideal para treinar a previsão.

Idempotente: trunca e re-insere a cada execução.

Uso:
    python -m app.infrastructure.seed
"""
from __future__ import annotations

import datetime
import math
import time

import psycopg2

from app.infrastructure.config import DATABASE_URL

_N_POINTS = 720       # 6 horas @ 30s/ponto
_INTERVAL_S = 30
_SPIKE_START = 0.85   # spike começa nos últimos 15% (~54 min atrás)

# Cada entrada:
#   base      — nível estável
#   amp_hour  — amplitude do ciclo horário  (período: 120 pts = 60 min)
#   amp_short — amplitude do ciclo curto    (período:  20 pts = 10 min)
#   spike     — incremento máximo no pico
_METRIC_CONFIGS: dict[str, dict] = {
    # ---- métricas originais ----
    "cpu_usage": {
        "base": 45.0, "amp_hour": 8.0, "amp_short": 3.0, "spike": 38.0,
    },
    "request_latency_ms": {
        "base": 200.0, "amp_hour": 35.0, "amp_short": 15.0, "spike": 220.0,
    },
    "error_rate": {
        "base": 0.010, "amp_hour": 0.003, "amp_short": 0.001, "spike": 0.034,
    },
    # ---- novas métricas ----
    "memory_usage_percent": {
        "base": 62.0, "amp_hour": 4.0, "amp_short": 1.5, "spike": 25.0,
    },
    "db_query_latency_ms": {
        "base": 50.0, "amp_hour": 12.0, "amp_short": 6.0, "spike": 160.0,
    },
    "active_connections": {
        "base": 120.0, "amp_hour": 25.0, "amp_short": 10.0, "spike": 390.0,
    },
    # ---- carga do servidor ----
    "load_avg_1m": {
        "base": 1.2, "amp_hour": 0.4, "amp_short": 0.2, "spike": 3.2,
    },
    "load_avg_5m": {
        "base": 1.0, "amp_hour": 0.3, "amp_short": 0.1, "spike": 2.8,
    },
    "disk_io_percent": {
        "base": 35.0, "amp_hour": 10.0, "amp_short": 5.0, "spike": 52.0,
    },
    # ---- métricas saudáveis (sem alerta — spike pequeno, longe do threshold) ----
    "p99_response_ms": {
        "base": 280.0, "amp_hour": 18.0, "amp_short": 7.0, "spike": 15.0,
    },
    "batch_job_duration_s": {
        "base": 45.0, "amp_hour": 4.0, "amp_short": 2.0, "spike": 8.0,
    },
}


def _generate_series(cfg: dict, n: int = _N_POINTS) -> list[float]:
    """Série determinística com sazonalidade dupla e spike no final."""
    spike_start_idx = int(n * _SPIKE_START)
    values: list[float] = []
    for i in range(n):
        hourly = cfg["amp_hour"]  * math.sin(2 * math.pi * i / 120)  # ciclo 60 min
        short  = cfg["amp_short"] * math.sin(2 * math.pi * i / 20)   # ciclo 10 min
        val = cfg["base"] + hourly + short
        if i >= spike_start_idx:
            progress = (i - spike_start_idx) / max(n - spike_start_idx - 1, 1)
            val += cfg["spike"] * progress
        values.append(round(max(val, 0.0), 6))
    return values


def _wait_for_db(retries: int = 20, delay: float = 3.0) -> psycopg2.extensions.connection:
    for attempt in range(1, retries + 1):
        try:
            conn = psycopg2.connect(DATABASE_URL)
            print(f"[seed] TimescaleDB pronto (tentativa {attempt}).")
            return conn
        except psycopg2.OperationalError as exc:
            print(f"[seed] Aguardando DB... ({attempt}/{retries}): {exc}")
            time.sleep(delay)
    raise RuntimeError("TimescaleDB não ficou disponível a tempo.")


def seed() -> None:
    conn = _wait_for_db()
    now = datetime.datetime.now(datetime.timezone.utc)
    rows: list[tuple] = []

    for metric_name, cfg in _METRIC_CONFIGS.items():
        for i, val in enumerate(_generate_series(cfg)):
            offset_s = (_N_POINTS - 1 - i) * _INTERVAL_S
            ts = now - datetime.timedelta(seconds=offset_s)
            rows.append((ts, metric_name, val))

    with conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE metrics")
            cur.executemany(
                "INSERT INTO metrics (time, app_name, metric_name, value) VALUES (%s, 'demo', %s, %s)",
                rows,
            )

    conn.close()
    print(f"[seed] {len(rows)} pontos inseridos em {len(_METRIC_CONFIGS)} métricas.")


if __name__ == "__main__":
    seed()
