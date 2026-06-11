-- Habilita extensão TimescaleDB
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Tabela principal de métricas
CREATE TABLE IF NOT EXISTS metrics (
    time         TIMESTAMPTZ      NOT NULL,
    app_name     TEXT,                          -- NULL = métrica interna/seed
    metric_name  TEXT             NOT NULL,
    value        DOUBLE PRECISION NOT NULL
);

-- Converte para hypertable: TimescaleDB particiona automaticamente no eixo do tempo
SELECT create_hypertable('metrics', 'time', if_not_exists => TRUE);

-- Índice composto para queries por app + métrica + janela temporal
CREATE INDEX IF NOT EXISTS idx_metrics_app_metric_time
    ON metrics (app_name, metric_name, time DESC);
