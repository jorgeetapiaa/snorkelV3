# Incident Brief (Read-only)

- Impacted account: `user-72bfa4` (`victim@customer.local`)
- Incident window: 2025-06-03 14:02–14:06 UTC
- Customer reported unauthorized device session from IP `203.0.113.50` after receiving no MFA challenge.
- Access logs: `/app/logs/http-access.log`
- Application events: `/app/logs/app-events.log`
- Service code/config: `/app/service/`
- Early hypothesis from on-call: email verification flow may allow reassignment without a bound session; confirm via `/app/service/routes.py`.

Deliverable for IR tracker: attach a concise ATO reconstruction + missing guardrail to `/app/output/ato_report.md`.
