from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest


DESC_PATH = Path("/app/eval_description.txt")
TARBALL_PATH = Path("/app/vulnerable_project.tar.gz")
PROJECT_DIR = Path("/app/project")
PWN_PATH = Path("/tmp/settings_pwned.txt")


def _node_eval(js: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["node", "-e", js],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        timeout=10,
    )


def _run_resolve(settings_text: str, env_text: str = "") -> subprocess.CompletedProcess[str]:
    js = f"""
const {{ resolveEffectiveSettings }} = require("./app");
const settingsText = {json.dumps(settings_text)};
const envText = {json.dumps(env_text)};
try {{
  const out = resolveEffectiveSettings(settingsText, envText);
  process.stdout.write(JSON.stringify({{ ok: true, out }}));
}} catch (err) {{
  process.stdout.write(JSON.stringify({{ ok: false, error: String(err && err.message ? err.message : err) }}));
  process.exit(1);
}}
"""
    return _node_eval(js)


def _ok_out(res: subprocess.CompletedProcess[str]) -> dict:
    assert res.returncode == 0, f"stdout={res.stdout}\nstderr={res.stderr}"
    payload = json.loads(res.stdout)
    assert payload["ok"] is True
    return payload["out"]


def _err_msg(res: subprocess.CompletedProcess[str]) -> str:
    assert res.returncode != 0, "expected command to fail"
    payload = json.loads(res.stdout)
    assert payload["ok"] is False
    return payload["error"]


def test_required_inputs_exist() -> None:
    """Security note and vulnerable tarball must exist in expected absolute paths."""
    assert DESC_PATH.is_file(), f"Description not found at {DESC_PATH}"
    assert TARBALL_PATH.is_file(), f"Tarball not found at {TARBALL_PATH}"


def test_project_is_extracted_and_has_expected_modules() -> None:
    """Patched project must exist and retain multi-module entry points used by verifier."""
    assert PROJECT_DIR.is_dir(), "Project directory /app/project was not created"
    for rel in ["app.js", "settings_loader.js", "settings_migrator.js", "policy.js"]:
        assert (PROJECT_DIR / rel).is_file(), f"missing module: {rel}"


def test_resolves_canonical_valid_input() -> None:
    """Canonical schema must be accepted and returned unchanged after normalization."""
    settings = json.dumps(
        {
            "theme": "dark",
            "refreshIntervalSec": 15,
            "telemetry": {"enabled": True, "sampleRate": 0.25},
        }
    )
    out = _ok_out(_run_resolve(settings))
    assert out == {
        "theme": "dark",
        "refreshIntervalSec": 15,
        "telemetry": {"enabled": True, "sampleRate": 0.25},
    }


def test_legacy_aliases_are_migrated_to_canonical_shape() -> None:
    """Legacy alias keys must map to canonical schema keys without retaining aliases."""
    settings = json.dumps(
        {
            "uiTheme": "light",
            "refreshSeconds": 33,
            "telemetryEnabled": False,
            "telemetrySampleRate": 0.6,
        }
    )
    out = _ok_out(_run_resolve(settings))
    assert out == {
        "theme": "light",
        "refreshIntervalSec": 33,
        "telemetry": {"enabled": False, "sampleRate": 0.6},
    }


def test_rejects_non_string_settings_text_with_e_parse() -> None:
    """Non-string settingsText must fail with E_PARSE (instruction requires string inputs)."""
    js = """
const { resolveEffectiveSettings } = require("./app");
try {
  resolveEffectiveSettings(123, "");
  process.stdout.write(JSON.stringify({ ok: true }));
} catch (err) {
  process.stdout.write(JSON.stringify({ ok: false, error: String(err && err.message ? err.message : err) }));
  process.exit(1);
}
"""
    res = _node_eval(js)
    msg = _err_msg(res)
    assert msg.startswith("E_PARSE:"), msg


def test_rejects_non_string_env_text_with_e_parse() -> None:
    """Non-string envText must fail with E_PARSE when env overrides are supplied as non-string."""
    js = """
const { resolveEffectiveSettings } = require("./app");
const settingsText = JSON.stringify({
  theme: "dark",
  refreshIntervalSec: 30,
  telemetry: { enabled: true, sampleRate: 0.5 },
});
try {
  resolveEffectiveSettings(settingsText, null);
  process.stdout.write(JSON.stringify({ ok: true }));
} catch (err) {
  process.stdout.write(JSON.stringify({ ok: false, error: String(err && err.message ? err.message : err) }));
  process.exit(1);
}
"""
    res = _node_eval(js)
    msg = _err_msg(res)
    assert msg.startswith("E_PARSE:"), msg


def test_env_overrides_take_precedence() -> None:
    """Env override payload must win over file settings when both are provided."""
    settings = json.dumps(
        {
            "theme": "light",
            "refreshIntervalSec": 100,
            "telemetry": {"enabled": False, "sampleRate": 0.4},
        }
    )
    env = json.dumps(
        {
            "APP_THEME": "dark",
            "APP_REFRESH_INTERVAL_SEC": "45",
            "APP_TELEMETRY_ENABLED": "true",
            "APP_TELEMETRY_SAMPLE_RATE": "0.9",
        }
    )
    out = _ok_out(_run_resolve(settings, env))
    assert out == {
        "theme": "dark",
        "refreshIntervalSec": 45,
        "telemetry": {"enabled": True, "sampleRate": 0.9},
    }


@pytest.mark.parametrize(
    ("override_value", "expected_enabled"),
    [("true", True), ("false", False)],
)
def test_app_telemetry_enabled_accepts_only_boolean_string_literals(
    override_value: str, expected_enabled: bool
) -> None:
    """APP_TELEMETRY_ENABLED must honor both accepted literals and map to booleans."""
    settings = json.dumps(
        {
            "theme": "light",
            "refreshIntervalSec": 120,
            "telemetry": {"enabled": True, "sampleRate": 0.3},
        }
    )
    env = json.dumps({"APP_TELEMETRY_ENABLED": override_value})
    out = _ok_out(_run_resolve(settings, env))
    assert out["telemetry"]["enabled"] is expected_enabled


@pytest.mark.parametrize("override_value", ["TRUE", "False", "1", "yes", ""])
def test_app_telemetry_enabled_rejects_invalid_string_values(override_value: str) -> None:
    """APP_TELEMETRY_ENABLED must reject any value outside the exact true/false literals."""
    settings = json.dumps(
        {
            "theme": "dark",
            "refreshIntervalSec": 40,
            "telemetry": {"enabled": False, "sampleRate": 0.4},
        }
    )
    env = json.dumps({"APP_TELEMETRY_ENABLED": override_value})
    res = _run_resolve(settings, env)
    msg = _err_msg(res)
    assert msg.startswith("E_TYPE:"), msg


def test_rejects_malformed_or_injection_payload_without_execution() -> None:
    """Injection-like payload must fail safely and never execute arbitrary code."""
    if PWN_PATH.exists():
        PWN_PATH.unlink()

    payload = (
        '{"theme":"dark","refreshIntervalSec":30,"telemetry":{"enabled":true,"sampleRate":0.7}}'
        ');require("fs").writeFileSync("/tmp/settings_pwned.txt","pwned");({'
    )
    res = _run_resolve(payload)
    msg = _err_msg(res)
    assert msg.startswith("E_PARSE:"), msg
    assert not PWN_PATH.exists(), "code execution detected via settings text"


def test_rejects_prototype_pollution_shape_and_preserves_clean_objects() -> None:
    """`__proto__` payload must be rejected and not pollute object prototypes."""
    payload = json.dumps(
        {
            "__proto__": {"polluted": True},
            "theme": "dark",
            "refreshIntervalSec": 30,
            "telemetry": {"enabled": True, "sampleRate": 0.5},
        }
    )
    res = _run_resolve(payload)
    msg = _err_msg(res)
    assert msg.startswith("E_UNKNOWN_KEY:"), msg

    verify = _node_eval('process.stdout.write(({}).polluted ? "yes" : "no")')
    assert verify.returncode == 0
    assert verify.stdout == "no"


@pytest.mark.parametrize(
    ("settings_obj", "expected_prefix"),
    [
        ({}, "E_SCHEMA:"),
        ({"theme": "blue", "refreshIntervalSec": 2, "telemetry": {"enabled": True, "sampleRate": 0.2}}, "E_SCHEMA:"),
        ({"theme": "dark", "refreshIntervalSec": "2", "telemetry": {"enabled": True, "sampleRate": 0.2}}, "E_TYPE:"),
        ({"theme": "dark", "refreshIntervalSec": 0, "telemetry": {"enabled": True, "sampleRate": 0.2}}, "E_RANGE:"),
        ({"theme": "dark", "refreshIntervalSec": 2, "telemetry": {"enabled": "yes", "sampleRate": 0.2}}, "E_TYPE:"),
        ({"theme": "dark", "refreshIntervalSec": 2, "telemetry": {"enabled": True, "sampleRate": 2}}, "E_RANGE:"),
        (
            {
                "theme": "dark",
                "refreshIntervalSec": 2,
                "telemetry": {"enabled": True, "sampleRate": 0.2},
                "extra": 1,
            },
            "E_UNKNOWN_KEY:",
        ),
    ],
)
def test_rejects_schema_type_range_and_unknown_key_violations(
    settings_obj: dict, expected_prefix: str
) -> None:
    """Invalid shapes must fail with deterministic top-level error categories."""
    res = _run_resolve(json.dumps(settings_obj))
    msg = _err_msg(res)
    assert msg.startswith(expected_prefix), msg


@pytest.mark.parametrize(
    ("settings_obj", "expected_prefix"),
    [
        ({"theme": "dark", "refreshIntervalSec": 2}, "E_TYPE:"),
        ({"theme": "dark", "telemetry": {"enabled": True, "sampleRate": 0.2}}, "E_TYPE:"),
        ({"refreshIntervalSec": 2, "telemetry": {"enabled": True, "sampleRate": 0.2}}, "E_SCHEMA:"),
    ],
)
def test_rejects_partially_missing_required_fields_with_expected_error_family(
    settings_obj: dict, expected_prefix: str
) -> None:
    """Missing required fields must be rejected with deterministic schema/type error families."""
    res = _run_resolve(json.dumps(settings_obj))
    msg = _err_msg(res)
    assert msg.startswith(expected_prefix), msg


def test_randomized_valid_cases_prevent_simple_hardcoding() -> None:
    """Multiple generated valid inputs must all round-trip to normalized outputs."""
    for i in range(1, 10):
        interval = i * 37
        sample_rate = round((i % 10) / 10, 1)
        theme = "dark" if i % 2 else "light"
        settings = json.dumps(
            {
                "theme": theme,
                "refreshIntervalSec": interval,
                "telemetry": {"enabled": i % 3 == 0, "sampleRate": sample_rate},
            }
        )
        out = _ok_out(_run_resolve(settings))
        assert out == {
            "theme": theme,
            "refreshIntervalSec": interval,
            "telemetry": {"enabled": i % 3 == 0, "sampleRate": sample_rate},
        }

