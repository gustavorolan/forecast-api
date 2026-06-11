# TOTO Forecast API

API de previsão de séries temporais e detecção de anomalias em métricas de aplicação, usando o modelo [Datadog/Toto-2.0-22m](https://huggingface.co/Datadog/Toto-2.0-22m).

## Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) e Docker Compose
- Python 3.12+ (apenas para baixar as dependências do build)

## Setup rápido

```bash
git clone https://github.com/gustavorolan/forecast-api.git
cd forecast-api
```

**1. Baixar wheels** (não ficam no Git — ~300 MB):

```powershell
# Windows
.\scripts\download-packages.ps1
```

```bash
# Linux / macOS
chmod +x scripts/download-packages.sh
./scripts/download-packages.sh
```

**2. Subir o stack:**

```bash
docker compose up --build
```

Na primeira execução, o modelo TOTO (~605 MB) é baixado do Hugging Face e cacheado no volume Docker `hf_cache`.

## URLs

| Serviço | URL |
|---------|-----|
| Swagger UI | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |
| pgAdmin | http://localhost:5050 (`admin@toto.com` / `admin`) |
| TimescaleDB | `localhost:5432` (`toto` / `toto`) |

## Teste rápido

O seed automático cria o app `demo` com 12 métricas e spikes para testar alertas:

```bash
curl http://localhost:8000/forecast/demo?horizon_minutes=10
```

Enviar métricas:

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '[{"app":"pagamentos","metric":"latency_ms","value":320.5}]'
```

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `DATABASE_URL` | `postgresql://toto:toto@localhost:5432/toto` | Conexão PostgreSQL/TimescaleDB |
| `HF_HOME` | `/app/.hf_cache` (Docker) | Cache do modelo Hugging Face |
| `ALERT_STEP_SECONDS` | `30` | Intervalo entre passos da previsão (segundos) |
| `ALERT_SIGMA` | `3.0` | Sigma padrão para threshold dinâmico |
| `TOTO_NUM_SAMPLES` | — | Opcional: amostras MC (mais = melhor qualidade, mais lento) |

## Documentação completa

Abra **[README.html](README.html)** no navegador para entender arquitetura, parâmetros da API, alertas e o que foi implementado.
