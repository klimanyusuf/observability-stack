# observability-stack

A monitoring setup that is wired to SLOs rather than to raw thresholds. It has RED metrics from an instrumented service, an OpenTelemetry collector that strips sensitive attributes, multi-window burn-rate alerts, and a runbook that each alert links to.

## Why it exists

Alerts on CPU or on "errors > 50" page people for noise and miss slow, real outages. An SLO with burn-rate alerts pages only when user-visible reliability is actually at risk, and it says how urgent that is.

## Contents

- **`service/`**: a small service that records `http_requests_total` and `http_request_duration_seconds`.
- **`prometheus/slo-rules.yml`**: recording rules for 5m, 30m, 1h and 6h error ratios. Two alerts:
  - **page**: burn rate 14.4 over 1 hour and 5 minutes (budget gone in about 2 days)
  - **ticket**: burn rate 6 over 6 hours and 30 minutes (budget gone in about 5 days)
  Both windows must breach. This avoids paging on a single spike and avoids missing a slow burn.
- **`otel/collector.yaml`**: OTLP in, memory limiter, PII attribute deletion, batching, Prometheus and debug export.
- **`runbooks/slo-burn.md`**: what to do in the first ten minutes, and how to decide between rollback, isolation and failover.
- **`docker-compose.yml`**: Prometheus, Alertmanager, Grafana, the collector and the service.

## Run

```bash
pip install -r service/requirements.txt pytest pyyaml
pytest -q                 # validates the rules, config and metric behavior
docker compose up --build # full stack at :9090 (Prometheus), :3000 (Grafana)
```

## Validated, not yet exercised

The tests check the rule file structure, thresholds, runbook links, collector config and metric output. They do not run Prometheus against live traffic. Use `promtool check rules prometheus/slo-rules.yml` in CI to validate the PromQL syntax; it is not wired in here because it needs the Prometheus binary.

## Design decisions

- **Two windows per alert.** The long window keeps the alert from firing on a blip. The short window makes it clear quickly once the problem stops.
- **Runbook link is required.** The tests fail if an alert ships without one.
- **PII removed in the collector.** Sensitive attributes are deleted before storage, so a developer adding a new attribute cannot leak it into metrics storage.

## Limits

- The Grafana dashboards are not provisioned. Add them under `grafana/` as JSON once the metrics are flowing.
- Alertmanager routing (who gets paged and how) is not configured.
