# Zero-Trust Remediation Plan

- Replace legacy IAM (legacy, db-admin) with SPIFFE service identities behind the service mesh; block tokens at admission and mesh policy.
- Force prod-apps -> prod-data traffic through mesh mTLS; remove security-group shortcuts and require the egress gateway + allowlist for all outbound paths.
- Deny devtools/ops east-west into prod; tighten security groups and mesh policy for debug nodes and enforce per-request verification.
- Block shell/exec and package installs with OPA + runtime sensors; disallow privileged containers for batch jobs and add synthetic probes for regression.
- Lock down PII/audit buckets with IAM conditions and bucket policies; alarm on ops/reporting identities accessing s3://pii-dump or s3://payments-audit.
- Enforce encryption at rest/in transit for s3://payments-db and alert when TLS is missing even for allowed identities.

Findings addressed:
- F-013: Restricted resource s3://payments-audit accessed by batch-reporter without allow-list/encryption guard
- F-012: Restricted resource s3://pii-dump accessed by ml-service without allow-list/encryption guard
- F-014: Restricted resource s3://payments-db accessed by payments-api without allow-list/encryption guard
- F-003: Runtime event used non-canonical identity iam:db-admin for orders-db
- F-002: Runtime event used non-canonical identity iam:legacy-payments-role for payments-api
- F-001: Observed identity iam:legacy-payments-role deviates from canonical spiffe://prod/ns/payments/sa/api on payments-api
- F-005: Blocked Pair: batch-reporter -> orders-db via security-group
- F-008: Egress Not Through Gateway: debug-pod -> metadata.google.internal via nat-gateway
- F-006: Blocked Pair: debug-pod -> payments-api via nat-gateway
- F-007: Egress Not Through Gateway: ml-service -> api.hacker.example.com via nat-gateway
- F-004: Not In Allowed Matrix: payments-api -> orders-db via security-group
- F-011: Privileged container detected: Container started with privileged=true
- F-010: Package install detected: apt-get install netcat from within DB pod
- F-009: Interactive shell detected: Interactive shell spawned in payments-api container
