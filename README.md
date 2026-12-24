# Demo app with OpenTelemetry monitoring

A small FastAPI app that counts visits in Redis, now with **metrics, logs and traces**.
Everything starts with one Docker Compose command.

```
                                  ┌─ metrics ─> Prometheus ─┐
visitor ─> app ─> OTel Collector ─┼─ logs ────> Loki ───────┼─> Grafana
                                  └─ traces ──> Jaeger ─────┘
```

**Kubernetes version (k3s, Helm, CloudNativePG):** see [k8s/README.md](k8s/README.md).

## Run it

You need Docker Desktop to be running.

```bash
docker compose up -d --build
```

Wait about a minute, then open:

| Page | Address | What it shows |
|---|---|---|
| Grafana | http://localhost:3000 | One dashboard with metrics, logs and traces |
| Jaeger | http://localhost:16686 | Every request, step by step |
| Prometheus | http://localhost:9090 | The raw metrics |
| App | http://localhost:8000 | The app itself |

Two pages are "bad" on purpose, so there is something to investigate:
http://localhost:8000/slow and http://localhost:8000/error

Stop it with `docker compose down`.

## The four metrics

| Dashboard panel | Metric | Where it comes from |
|---|---|---|
| Requests per second | `http_server_request_duration_seconds_count` | FastAPI plugin |
| Average response time | `http_server_request_duration_seconds_sum / _count` | FastAPI plugin |
| Errors per minute | the same count, only 5xx answers | FastAPI plugin |
| Total visits by endpoint | `app_visits_total` | our own counter |

## What each file does

| File | Job |
|---|---|
| `main.py` | The app and its pages. Writes the log messages. |
| `src/telemetry.py` | Turns on metrics, logs and traces and sends them to the Collector. |
| `src/services/visits_service.py` | Counts visits in Redis and in our own metric. |
| `docker-compose.yml` | Starts all 8 containers together. |
| `observability/otel-collector.yaml` | Decides where metrics, logs and traces go. |
| `observability/prometheus.yml` | Tells Prometheus to collect the metrics every 5 seconds. |
| `observability/grafana/` | Connects Grafana to the data and loads the dashboard. |
| `observability/traffic.py` | Fake visitors, so the graphs are never empty. |
