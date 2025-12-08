#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -euo pipefail

DATA_DIR="/app/environment/data"
OUTPUT_DIR="/app/output"
mkdir -p "${OUTPUT_DIR}"

python3 - <<'PY'
from __future__ import annotations

import json
from pathlib import Path

DATA_DIR = Path("/app/environment/data")
OUTPUT_DIR = Path("/app/output")


def load_simple_yaml(path: Path) -> dict:
    """Tiny YAML subset loader for key/list pairs without external deps."""
    data: dict[str, list[str] | str] = {}
    current: str | None = None
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("-") and current:
            data.setdefault(current, []).append(line.lstrip("-").strip())
        elif ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val:
                data[key] = val
                current = None
            else:
                data[key] = []
                current = key
    return data


org = load_simple_yaml(DATA_DIR / "org_profile.yaml")
inventory = json.loads((DATA_DIR / "cloud_inventory.json").read_text())
findings = json.loads((DATA_DIR / "iam_findings.json").read_text())
compliance = (DATA_DIR / "compliance_requirements.md").read_text().strip()

aws_accounts = [f"AWS {acct['name']} ({acct['id']})" for acct in inventory.get("aws_accounts", [])]
azure_subs = [f"Azure {sub['name']} ({sub['id']})" for sub in inventory.get("azure_subscriptions", [])]
gcp_projects = [f"GCP {proj['name']} ({proj['id']})" for proj in inventory.get("gcp_projects", [])]

ci_systems = [ci["name"] for ci in inventory.get("cicd_systems", [])]
reg_reqs = ", ".join(org.get("regulatory_requirements", []))
business_units = ", ".join(org.get("business_units", []))
regions = ", ".join(org.get("regions_in_scope", []))
principles = ", ".join(org.get("security_principles", []))
idp = org.get("identity_provider", "Entra ID")

overview = [
    "Audit findings highlight:",
    f"- {findings['long_lived_credentials'][0]}",
    f"- {findings['missing_mfa'][0]}",
    f"- {findings['overprivileged_roles'][0]}",
    f"- {findings['unmanaged_third_party_apps'][0]}",
    "",
    f"Design centralizes authentication in {idp}, aligns with {reg_reqs}, and enforces least privilege across AWS, Azure, and GCP for business units {business_units}.",
    f"Regions in scope: {regions}. Security principles: {principles}.",
]

aws_nodes = "\n    ".join([f"AWS{idx}[AWS {name}]" for idx, name in enumerate(aws_accounts, start=1)])
azure_nodes = "\n    ".join([f"AZ{idx}[Azure {name}]" for idx, name in enumerate(azure_subs, start=1)])
gcp_nodes = "\n    ".join([f"GCP{idx}[GCP {name}]" for idx, name in enumerate(gcp_projects, start=1)])

diagram = f"""```mermaid
flowchart LR
    IdP[{idp}]
    {aws_nodes}
    {azure_nodes}
    {gcp_nodes}
    CI[CI/CD ({', '.join(ci_systems)})]
    Vendor[Third-party vendors]
    Logs[Central logging + SIEM]

    IdP -->|SAML/OIDC + MFA| AWS1
    IdP -->|SAML/OIDC + MFA| AZ1
    IdP -->|OIDC workforce federation| GCP1
    CI -->|OIDC tokens with aud pinning| AWS1
    CI -->|OIDC tokens with aud pinning| AZ1
    CI -->|OIDC tokens with aud pinning| GCP1
    Vendor -->|Scoped SAML trust| AWS1
    AWS1 --> Logs
    AZ1 --> Logs
    GCP1 --> Logs
```"""

blueprint = "\n".join(
    [
        "# Overview",
        "\n".join(overview),
        "",
        "# Architecture Diagram",
        diagram,
        "",
        "# Identity Types and Flows",
        "- Human workforce users authenticate with Entra ID + MFA; assume roles in "
        f"AWS accounts {', '.join(aws_accounts)}, Azure subscriptions {', '.join(azure_subs)}, "
        f"and GCP projects {', '.join(gcp_projects)}; 60-minute sessions with re-authentication for elevation.",
        f"- CI/CD and automation ({', '.join(ci_systems)}) use OIDC to exchange short-lived tokens for deployment roles; tokens capped at 60 minutes with audience and repo/branch restrictions.",
        "- Third-party/vendor access uses vetted SAML into constrained roles with permission boundaries; MFA asserted and access timeboxed for break-fix.",
        "",
        "# Cloud-Specific Federation Patterns",
        "## AWS",
        "- Federated IAM roles only; deprecate IAM users and long-lived credentials (address long-lived credentials and lack_of_role_boundaries).",
        "- Role session policies and permission boundaries for contractors/vendors; isolate prod account payments-prod from non-prod.",
        "- AWS SSO/IdP integration for workforce; break-glass roles tested quarterly with MFA and logging to shared-services.",
        "## Azure",
        "- Entra ID groups plus PIM for just-in-time elevation in core-platform and customer-facing subscriptions.",
        "- Approvals and MFA for privileged assignments; migrate off classic admins.",
        "- Managed identities for workloads deployed via GitLab CI to avoid embedded secrets.",
        "## GCP",
        "- Workforce and Workload Identity Federation map Entra groups to service accounts in analytics-prod-123 and exp-qa-456.",
        "- Remove legacy service account keys; enforce project separation between analytics-prod-123 and exp-qa-456.",
        "- Restrict external identities to scoped audiences per project.",
        "",
        "# Security Controls and Guardrails",
        "- Enforce MFA and centralized authentication via Entra ID; block console users without MFA.",
        "- Prohibit long-lived credentials; require OIDC/SAML federation with short-lived tokens and 60-minute session limits.",
        "- Log sign-in, token exchange, and role assumption events to central SIEM; retain 365 days.",
        "- Rotate trust anchors and signing keys regularly; enforce audience and issuer pinning for CI/CD OIDC providers.",
        "- Apply permission boundaries and environment tags to enforce clear role scopes and avoid cross-env privilege bleed.",
        "",
        "# Implementation Roadmap",
        "- Phase 0: Inventory long-lived credentials in payments-prod, Azure legacy admins, and GCP service account keys; map Entra groups to business units.",
        f"- Phase 1: Enable IdP federation in AWS, Azure, and GCP; create baseline workforce roles aligned to {reg_reqs}.",
        "- Phase 2: Migrate CI/CD jobs (GitHub Actions, GitLab CI) to OIDC-based federation; remove stored keys and enforce audience pinning.",
        "- Phase 3: Enforce guardrails via AWS SCPs, Azure policies, and GCP org policies for MFA, no long-lived credentials, and environment separation.",
        "- Phase 4: Validate logging to shared-services SIEM, execute break-glass drills, and establish quarterly reviews of PIM and role scopes.",
        "",
        compliance,
    ]
)
(OUTPUT_DIR / "cross_cloud_identity_blueprint.md").write_text(blueprint + "\n")

rows = [
    [
        idp,
        aws_accounts[1] if len(aws_accounts) > 1 else aws_accounts[0],
        "human workforce",
        "SAML/OIDC SSO role assumption",
        "MFA required; group-based access; session<=60 minutes",
        "Addresses PCI DSS and long_lived_credentials finding",
    ],
    [
        idp,
        azure_subs[1] if len(azure_subs) > 1 else azure_subs[0],
        "human workforce",
        "SAML with PIM",
        "JIT with approval; MFA enforced; elevation<=60 minutes",
        "Mitigates missing_mfa and overprivileged_roles",
    ],
    [
        idp,
        gcp_projects[0],
        "human workforce",
        "OIDC workforce federation",
        "MFA required; group mapping; project scoped; session<=60 minutes",
        "Supports SOC 2 workforce access control",
    ],
    [
        ci_systems[0],
        f"AWS {aws_accounts[0]}",
        "ci/cd automation",
        "OIDC token exchange",
        "aud=sts.amazonaws.com; branch=main; token<=60 minutes",
        "Replaces static pipeline keys in AWS",
    ],
    [
        ci_systems[1] if len(ci_systems) > 1 else ci_systems[0],
        azure_subs[0],
        "ci/cd automation",
        "OIDC enterprise app trust",
        "appId restricted; environment=prod; token<=60 minutes",
        "Deploys Azure resources without classic admins",
    ],
    [
        "Vendor IdP",
        f"AWS {aws_accounts[0]}",
        "third_party vendor",
        "SAML assertion",
        "MFA at vendor IdP; timeboxed; permission boundary=vendor support",
        "Addresses unmanaged_third_party_apps finding",
    ],
    [
        "Cloud accounts",
        "Central logging",
        "service",
        "Cross-account log forwarding",
        "TLS enforced; source accounts include payments-prod and analytics-prod-123",
        "Centralized audit trail across providers",
    ],
]

csv_lines = ["source_system,target_system,identity_type,trust_mechanism,conditions,notes"]
csv_lines.extend([",".join(row) for row in rows])
(OUTPUT_DIR / "trust_relationship_matrix.csv").write_text("\n".join(csv_lines) + "\n")

controls = {
    "global_principles": [
        {
            "id": "central-idp",
            "description": f"Centralize authentication in {idp} with MFA for all human and machine identities.",
        },
        {
            "id": "no-long-lived-credentials",
            "description": "Eliminate long-lived credentials; require short-lived federation for humans, CI/CD, and vendors.",
        },
        {
            "id": "logging-and-retention",
            "description": "Send sign-in, token exchange, and role assumption logs to shared-services SIEM with 365-day retention.",
        },
        {
            "id": "trusted-boundaries",
            "description": "Enforce environment-aware permission boundaries and audience pinning for all federated sessions.",
        },
        {
            "id": "break-glass-discipline",
            "description": "Maintain tested break-glass identities with MFA and quarterly drills.",
        },
    ],
    "identity_types": [
        {
            "name": "human_workforce",
            "authentication": "IdP SSO with MFA",
            "authorization_model": "Group-based role mapping in AWS accounts, Azure subscriptions via PIM, and GCP projects via workforce pools",
            "max_session_duration_minutes": 60,
            "elevation_mechanism": "Just-in-time elevation via PIM or scoped admin roles with approval",
            "notes": f"Covers engineers and support teams across {business_units}.",
        },
        {
            "name": "ci_cd_automation",
            "authentication": f"OIDC tokens from {', '.join(ci_systems)}",
            "authorization_model": "Scoped deployment roles or workload identities per environment and repository",
            "max_session_duration_minutes": 60,
            "elevation_mechanism": "Pipeline approvals with environment protections and branch conditions",
            "notes": "Replaces stored access keys; tokens include audience, issuer, and branch claims.",
        },
        {
            "name": "third_party_vendor",
            "authentication": "Vendor IdP SAML into constrained roles",
            "authorization_model": "Permission-boundary roles with timeboxed access",
            "max_session_duration_minutes": 60,
            "elevation_mechanism": "Explicit approval with ticket reference; no standing admin rights",
            "notes": "For vendors and auditors; aligns with SOC 2 and ISO 27001 requirements.",
        },
    ],
    "provider_controls": {
        "aws": [
            {
                "id": "aws-no-iam-users",
                "description": "Disallow creation of IAM users; enforce federated roles across accounts.",
                "enforcement_mechanism": "Service control policies and config rules",
                "risk_addressed": "Reduces exposure of long-lived credentials in payments-prod and shared-services.",
                "related_findings": ["long_lived_credentials"],
            },
            {
                "id": "aws-permission-boundaries",
                "description": "Require permission boundaries for contractors, vendors, and break-glass roles.",
                "enforcement_mechanism": "IAM permission boundaries and account baselines",
                "risk_addressed": "Contains overprivileged_roles and lack_of_role_boundaries.",
                "related_findings": ["overprivileged_roles", "lack_of_role_boundaries"],
            },
            {
                "id": "aws-oidc-cicd",
                "description": "Use OIDC trust for GitHub Actions and GitLab CI with audience pinning.",
                "enforcement_mechanism": "OIDC providers with condition keys on branch and repo",
                "risk_addressed": "Removes static pipeline keys and enforces environment scoping.",
                "related_findings": ["long_lived_credentials", "unmanaged_third_party_apps"],
            },
        ],
        "azure": [
            {
                "id": "azure-pim-mfa",
                "description": "Mandate PIM with MFA for privileged roles in core-platform and customer-facing subscriptions.",
                "enforcement_mechanism": "PIM policies with approvals and activation duration limits",
                "risk_addressed": "Closes missing_mfa gaps and reduces overprivileged_roles.",
                "related_findings": ["missing_mfa", "overprivileged_roles"],
            },
            {
                "id": "azure-managed-identities",
                "description": "Use managed identities for workloads instead of embedded secrets.",
                "enforcement_mechanism": "Policy assignments blocking service principals with client secrets",
                "risk_addressed": "Eliminates long-lived credentials in automation.",
                "related_findings": ["long_lived_credentials"],
            },
            {
                "id": "azure-role-scopes",
                "description": "Scope role assignments per environment and business unit.",
                "enforcement_mechanism": "Role assignment reviews and policy compliance checks",
                "risk_addressed": "Prevents lack_of_role_boundaries and enforces segregation of duties.",
                "related_findings": ["lack_of_role_boundaries"],
            },
        ],
        "gcp": [
            {
                "id": "gcp-workforce-identity",
                "description": "Use workforce identity pools for Entra ID groups mapped to service accounts.",
                "enforcement_mechanism": "IAM policy bindings with audience and issuer restrictions",
                "risk_addressed": "Mitigates missing_mfa and enforces centralized auth.",
                "related_findings": ["missing_mfa"],
            },
            {
                "id": "gcp-keyless-workloads",
                "description": "Disable legacy service account keys and use workload identity federation.",
                "enforcement_mechanism": "Org policies rejecting key creation; monitoring for key usage",
                "risk_addressed": "Removes long-lived credentials and enforces least privilege.",
                "related_findings": ["long_lived_credentials"],
            },
            {
                "id": "gcp-vendor-app-governance",
                "description": "Review and restrict third-party OAuth apps; require audience pinning.",
                "enforcement_mechanism": "App allowlists and conditional access for external identities",
                "risk_addressed": "Addresses unmanaged_third_party_apps and overprivileged access.",
                "related_findings": ["unmanaged_third_party_apps", "overprivileged_roles"],
            },
        ],
    },
    "monitoring_and_alerting": [
        {
            "id": "detect-long-lived",
            "description": "Alert on creation or use of IAM users, service account keys, or access keys older than 24 hours.",
            "coverage": ["aws", "azure", "gcp"],
            "related_findings": ["long_lived_credentials"],
        },
        {
            "id": "mfa-bypass",
            "description": "Alert on role assumptions or sign-ins without MFA challenge where required.",
            "coverage": ["aws", "azure", "gcp"],
            "related_findings": ["missing_mfa"],
        },
        {
            "id": "unexpected-audience",
            "description": "Detect OIDC tokens presented with unexpected audience/issuer claims from CI/CD or vendor IdPs.",
            "coverage": ["aws", "azure", "gcp"],
            "related_findings": ["unmanaged_third_party_apps"],
        },
        {
            "id": "privilege-usage",
            "description": "Log and alert on wildcard or high-privilege role usage, especially in payments-prod and analytics-prod-123.",
            "coverage": ["aws", "gcp"],
            "related_findings": ["overprivileged_roles", "lack_of_role_boundaries"],
        },
    ],
}

(OUTPUT_DIR / "federation_controls.json").write_text(json.dumps(controls, indent=2) + "\n")
PY
