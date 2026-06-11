from __future__ import annotations

import psycopg2
from psycopg2.extras import RealDictCursor

from app.domain.entities import MetricPoint
from app.infrastructure.config import DATABASE_URL
from app.use_cases.ports import MetricsRepository


class TimescaleMetricsRepository(MetricsRepository):
    def __init__(self, database_url: str = DATABASE_URL) -> None:
        self._database_url = database_url

    def _conn(self) -> psycopg2.extensions.connection:
        return psycopg2.connect(self._database_url)

    def get_last_10_minutes(self, metric_name: str, app_name: str | None = None) -> list[MetricPoint]:
        with self._conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT value,
                           to_char(time AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS') AS recorded_at
                    FROM   metrics
                    WHERE  metric_name = %s
                      AND  (app_name = %s OR (%s IS NULL AND app_name IS NULL))
                      AND  time >= NOW() - INTERVAL '6 hours'
                    ORDER  BY time ASC
                    """,
                    (metric_name, app_name, app_name),
                )
                return [
                    MetricPoint(value=r["value"], recorded_at=r["recorded_at"])
                    for r in cur.fetchall()
                ]

    def list_metrics(self, app_name: str | None = None) -> list[str]:
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT DISTINCT metric_name FROM metrics
                    WHERE (app_name = %s OR (%s IS NULL AND app_name IS NULL))
                    ORDER BY metric_name
                    """,
                    (app_name, app_name),
                )
                return [r[0] for r in cur.fetchall()]

    def list_apps(self) -> list[str]:
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT DISTINCT app_name FROM metrics WHERE app_name IS NOT NULL ORDER BY app_name"
                )
                return [r[0] for r in cur.fetchall()]

    def write_metrics(self, points: list[tuple[str | None, str, float, str | None]]) -> None:
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO metrics (time, app_name, metric_name, value)
                    VALUES (COALESCE(%s::timestamptz, NOW()), %s, %s, %s)
                    """,
                    [(ts, app, name, val) for app, name, val, ts in points],
                )
