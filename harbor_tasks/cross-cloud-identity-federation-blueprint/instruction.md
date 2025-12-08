## Task
Produce a cross-cloud identity federation blueprint that enforces strong, centralized access across AWS, Azure, and GCP using the enterprise IdP (Entra ID/Okta). You will not change real cloud environments—deliverables are textual only.

## Inputs to Use
Read all artifacts in `/app/environment/data`: `org_profile.yaml`, `cloud_inventory.json`, `iam_findings.json`, and `compliance_requirements.md`. They describe business units, regulatory obligations, current IAM posture, and audit findings (long-lived credentials, missing MFA, overprivileged roles, boundary gaps, unmanaged third-party apps).

## Required Outputs (absolute paths under `/app/output`)
- `/app/output/cross_cloud_identity_blueprint.md` with headings exactly in Markdown form (`# Overview`, `# Architecture Diagram`, `# Identity Types and Flows`, `# Cloud-Specific Federation Patterns`, `# Security Controls and Guardrails`, `# Implementation Roadmap`). The Architecture Diagram must be in Mermaid syntax (include the word `mermaid`) and show trust direction (arrows).
- `/app/output/trust_relationship_matrix.csv` with header `source_system,target_system,identity_type,trust_mechanism,conditions,notes`; include rows for IdP→cloud, CI/CD→cloud, vendor, and logging/forwarding relationships. Use the identity_type literals `human workforce`, `ci/cd automation`, and `third_party vendor` at minimum, and ensure there are rows targeting AWS, Azure, and GCP.
- `/app/output/federation_controls.json` as a JSON object containing `global_principles`, `identity_types`, `provider_controls` (`aws`, `azure`, `gcp`), and `monitoring_and_alerting`. Each provider control must be an object with keys: `id`, `description`, `enforcement_mechanism`, `risk_addressed`, and `related_findings` (an array of finding IDs from `iam_findings.json`, e.g., `long_lived_credentials`, `missing_mfa`, `overprivileged_roles`, `lack_of_role_boundaries`, `unmanaged_third_party_apps`). Global principles should be objects with at least `id` and `description`.

## Quality Bar
- Reflect the concrete details from `/app/environment/data` (e.g., Entra ID, PCI DSS, GitHub Actions, payments-prod, analytics-prod-123, MFA gaps, long-lived credentials) in the outputs.
- Explicitly include every list value from `org_profile.yaml` (business_units, regulatory_requirements, regions_in_scope, security_principles) in the blueprint narrative, and ensure the phrases `PCI DSS` and `GitHub Actions` appear.
- Explicitly map findings to provider-specific controls (e.g., long_lived_credentials in AWS, missing_mfa in Azure, unmanaged_third_party_apps in GCP where relevant).
- Emphasize least privilege, MFA, short-lived tokens, audience/issuer pinning, and just-in-time elevation.
- Ensure the blueprint narrative explicitly mentions “long-lived credentials” among the risks. Keep outputs deterministic (no timestamps or random IDs) and end each file with a trailing newline. Base content on the provided data rather than hardcoded guesses.
