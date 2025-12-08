# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

import csv
import json
from pathlib import Path


DATA_DIR = Path("/app/environment/data")
OUTPUT_DIR = Path("/app/output")


def test_input_artifacts_exist():
    """Ensure the reference data is available for the agent."""
    for name in [
        "org_profile.yaml",
        "cloud_inventory.json",
        "iam_findings.json",
        "compliance_requirements.md",
    ]:
        path = DATA_DIR / name
        assert path.exists(), f"Missing input artifact: {path}"


def test_blueprint_structure_and_content():
    """Blueprint should follow required structure and reference input data."""
    blueprint_path = OUTPUT_DIR / "cross_cloud_identity_blueprint.md"
    assert blueprint_path.exists(), "Blueprint file is missing"

    text = blueprint_path.read_text()
    assert text.endswith("\n"), "Blueprint must end with a single trailing newline"
    for heading in [
        "# Overview",
        "# Architecture Diagram",
        "# Identity Types and Flows",
        "# Cloud-Specific Federation Patterns",
        "# Security Controls and Guardrails",
        "# Implementation Roadmap",
    ]:
        assert heading in text, f"Heading '{heading}' missing from blueprint"

    for phrase in [
        "Entra ID",
        "PCI DSS",
        "GitHub Actions",
        "payments-prod",
        "analytics-prod-123",
        "long-lived credentials",
        "least privilege",
        "short-lived",
        "audience",
        "issuer",
        "just-in-time",
    ]:
        assert phrase in text, f"Blueprint should reference '{phrase}'"

    # Validate data reflection instead of hardcoding
    org_lines = (DATA_DIR / "org_profile.yaml").read_text().splitlines()
    org_values = [line.strip("- ").strip() for line in org_lines if line.strip().startswith("- ")]
    for val in org_values:
        assert val in text, f"Blueprint should incorporate org_profile value '{val}'"

    inventory = json.loads((DATA_DIR / "cloud_inventory.json").read_text())
    for acct in inventory.get("aws_accounts", []):
        assert acct["id"] in text or acct["name"] in text, "Blueprint should mention AWS inventory"
    for sub in inventory.get("azure_subscriptions", []):
        assert sub["id"] in text or sub["name"] in text, "Blueprint should mention Azure inventory"
    for proj in inventory.get("gcp_projects", []):
        assert proj["id"] in text or proj["name"] in text, "Blueprint should mention GCP inventory"
    for ci in inventory.get("cicd_systems", []):
        assert ci["name"] in text, "Blueprint should mention CI/CD systems from data"

    assert "mermaid" in text, "Include a text-based architecture diagram (e.g., Mermaid)"
    assert "-->" in text or "->" in text, "Architecture diagram should depict trust direction"


def test_trust_matrix_csv():
    """Trust matrix should capture cross-cloud relationships and CI/CD paths."""
    matrix_path = OUTPUT_DIR / "trust_relationship_matrix.csv"
    assert matrix_path.exists(), "Trust relationship matrix is missing"
    assert matrix_path.read_text().endswith("\n"), "Trust matrix must end with a trailing newline"

    with matrix_path.open() as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    expected_fields = [
        "source_system",
        "target_system",
        "identity_type",
        "trust_mechanism",
        "conditions",
        "notes",
    ]
    assert reader.fieldnames == expected_fields, "CSV header is incorrect"
    assert rows, "Trust relationship matrix must include at least one row"

    identity_types = {row["identity_type"] for row in rows}
    assert {"human workforce", "ci/cd automation", "third_party vendor"}.issubset(
        identity_types
    ), "Matrix must cover human, CI/CD, and vendor identities"

    assert any("AWS" in row["target_system"] for row in rows), "Missing AWS trust rows"
    assert any("Azure" in row["target_system"] for row in rows), "Missing Azure trust rows"
    assert any("GCP" in row["target_system"] for row in rows), "Missing GCP trust rows"
    assert any("Entra" in row["source_system"] or "IdP" in row["source_system"] for row in rows), "Matrix should include IdP-to-cloud trust"
    assert any(
        ("GitHub Actions" in row["source_system"] or "GitLab CI" in row["source_system"])
        and any(cloud in row["target_system"] for cloud in ["AWS", "Azure", "GCP"])
        for row in rows
    ), "Matrix should include CI/CD-to-cloud trust"
    assert any("logging" in row["target_system"].lower() or "log" in row["notes"].lower() for row in rows), "Trust matrix should include logging/forwarding relationship"

    inventory = json.loads((DATA_DIR / "cloud_inventory.json").read_text())
    targets = {row["target_system"] for row in rows}
    assert any(
        acct["id"] in target or acct["name"] in target for target in targets for acct in inventory.get("aws_accounts", [])
    ), "Trust matrix should reference AWS inventory from data"
    assert any(
        sub["id"] in target or sub["name"] in target for target in targets for sub in inventory.get("azure_subscriptions", [])
    ), "Trust matrix should reference Azure inventory from data"
    assert any(
        proj["id"] in target or proj["name"] in target for target in targets for proj in inventory.get("gcp_projects", [])
    ), "Trust matrix should reference GCP inventory from data"


def test_federation_controls_json_structure():
    """Controls JSON must follow schema and tie back to findings."""
    controls_path = OUTPUT_DIR / "federation_controls.json"
    assert controls_path.exists(), "Federation controls JSON is missing"
    assert controls_path.read_text().endswith("\n"), "federation_controls.json must end with a trailing newline"

    data = json.loads(controls_path.read_text())

    for key in ["global_principles", "identity_types", "provider_controls", "monitoring_and_alerting"]:
        assert key in data, f"Missing key '{key}' in federation_controls.json"

    assert data["global_principles"], "global_principles must not be empty"
    assert data["identity_types"], "identity_types must not be empty"
    assert data["monitoring_and_alerting"], "monitoring_and_alerting must not be empty"

    provider_controls = data["provider_controls"]
    for cloud in ["aws", "azure", "gcp"]:
        assert provider_controls.get(cloud), f"Provider controls for {cloud} are missing"
        for ctrl in provider_controls[cloud]:
            for required in ["id", "description", "enforcement_mechanism", "risk_addressed", "related_findings"]:
                assert required in ctrl, f"Control in {cloud} missing required key '{required}'"

    assert any(
        "long_lived_credentials" in ctrl.get("related_findings", [])
        for ctrl in provider_controls["aws"]
    ), "AWS controls should address long-lived credentials"
    assert any(
        "missing_mfa" in ctrl.get("related_findings", [])
        for ctrl in provider_controls["azure"]
    ), "Azure controls should address MFA gaps"
    assert any(
        "unmanaged_third_party_apps" in ctrl.get("related_findings", [])
        for ctrl in provider_controls["gcp"]
    ), "GCP controls should cover third-party app risks"
    assert any(
        "least privilege" in ctrl.get("description", "").lower()
        or "permission boundaries" in ctrl.get("description", "").lower()
        for cloud_controls in provider_controls.values()
        for ctrl in cloud_controls
    ), "Controls should explicitly reinforce least privilege or boundaries"

    assert any(
        "MFA" in principle.get("description", "")
        for principle in data["global_principles"]
    ), "Global principles should mention MFA enforcement"
