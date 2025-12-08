## Authentication and MFA
- Enforce MFA for all human logins and privileged actions across AWS, Azure, and GCP.
- Break-glass identities must be tested quarterly with audited approvals.

## Session Management
- Workforce sessions capped at 60 minutes with re-authentication for elevation.
- Machine identities use short-lived tokens (<= 60 minutes) with audience and issuer pinning.

## Logging and Monitoring
- Centralize sign-in, role assumption, and token exchange logs in the shared-services account and SIEM.
- Retain identity logs for at least 365 days with integrity protection.

## Segregation of Duties
- Separate deployment and approval roles; require dual control for production elevation.
- Apply environment-specific roles for prod vs. non-prod with clear permission boundaries.

## Privileged Access Management
- Use just-in-time elevation with approvals (PIM or equivalent) for admin roles.
- Rotate trust anchors and signing keys regularly; document vendor onboarding and offboarding.
