from pathlib import Path

import yaml
from prometheus_client import CollectorRegistry

from service.app import InstrumentedService

ROOT = Path(__file__).resolve().parent.parent


def load(path):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def all_rules():
    return [r for g in load("prometheus/slo-rules.yml")["groups"] for r in g["rules"]]


def test_prometheus_config_loads_the_rule_file_and_scrapes_both_targets():
    cfg = load("prometheus/prometheus.yml")
    assert "slo-rules.yml" in cfg["rule_files"]
    jobs = {j["job_name"] for j in cfg["scrape_configs"]}
    assert {"service", "otel-collector"} <= jobs


def test_burn_rate_thresholds_match_the_budget():
    budget = 0.001  # 99.9% SLO
    alerts = {r["alert"]: r for r in all_rules() if "alert" in r}
    page = alerts["SLOErrorBudgetBurnPage"]["expr"]
    ticket = alerts["SLOErrorBudgetBurnTicket"]["expr"]
    assert f"(14.4 * {budget})" in page and "rate1h" in page and "rate5m" in page
    assert f"(6 * {budget})" in ticket and "rate6h" in ticket and "rate30m" in ticket


def test_every_alert_has_severity_and_runbook():
    for r in all_rules():
        if "alert" in r:
            assert r["labels"]["severity"] in ("page", "ticket")
            assert r["annotations"]["runbook_url"].startswith("https://")


def test_recording_rules_exist_for_every_window_used_by_alerts():
    recorded = {r["record"] for r in all_rules() if "record" in r}
    assert recorded == {f"slo:http_error_ratio:rate{w}" for w in ("5m", "30m", "1h", "6h")}


def test_collector_drops_sensitive_attributes_before_export():
    cfg = load("otel/collector.yaml")
    deleted = {a["key"] for a in cfg["processors"]["attributes/drop-pii"]["actions"] if a["action"] == "delete"}
    assert "user.email" in deleted
    for pipe in cfg["service"]["pipelines"].values():
        assert "attributes/drop-pii" in pipe["processors"]


def test_compose_stack_has_the_expected_services():
    services = load("docker-compose.yml")["services"]
    assert {"service", "otel-collector", "prometheus", "alertmanager", "grafana"} <= set(services)


def test_service_records_red_metrics_with_status_codes():
    svc = InstrumentedService(CollectorRegistry(), seed=1)
    svc.failure_rate = 0.5
    codes = [svc.handle("/checkout") for _ in range(200)]
    assert {200, 500} == set(codes)
    text = svc.metrics().decode()
    assert 'http_requests_total{code="500",method="GET",route="/checkout"}' in text
    assert "http_request_duration_seconds_bucket" in text


def test_error_ratio_from_counters_matches_injected_failure_rate():
    svc = InstrumentedService(CollectorRegistry(), seed=3)
    svc.failure_rate = 0.2
    for _ in range(2000):
        svc.handle("/x")
    total = sum(s.value for m in svc.requests.collect() for s in m.samples if s.name == "http_requests_total")
    errors = sum(s.value for m in svc.requests.collect() for s in m.samples
                 if s.name == "http_requests_total" and s.labels["code"] == "500")
    assert abs(errors / total - 0.2) < 0.03
