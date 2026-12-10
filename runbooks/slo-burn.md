# Runbook: availability SLO burn

**Alerts:** `SLOErrorBudgetBurnPage` (page), `SLOErrorBudgetBurnTicket` (ticket)

## What the alert means

The 5xx ratio is burning the 0.1% error budget faster than the SLO allows. At the page threshold (14.4x), the monthly budget would be gone in about two days.

## First 10 minutes

1. Acknowledge the page. Open the Grafana "Service RED" dashboard.
2. Check the `route` and `code` breakdown. Is the spike on one route, or everywhere?
3. Check for a recent deploy. If one landed in the last hour, roll it back first and investigate second.
4. Check dependencies: database connections, upstream timeouts, queue depth.

## Decide

- **Recent deploy correlates:** roll back. Confirm the ratio falls within 10 minutes.
- **One route:** isolate it (feature flag or route-level circuit breaker) while the root cause is found.
- **No deploy, dependency failing:** fail over to the standby or degrade the affected feature.

## After the incident

- Write a blameless post-incident review within 3 business days.
- Record how much error budget was spent and whether the SLO itself needs to change.
