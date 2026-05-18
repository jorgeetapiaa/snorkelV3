"""
NIGHTMARE-LEVEL State-based verification tests for AI-Assisted Exploitation Remediation.
Version 4.1 - Maximum difficulty with 10 anti-agent mechanisms + 5 nuclei-template patterns.

NEW v4.1 Verification (Nuclei-Template Inspired):
- Must remove CVE-2025-29927 Next.js middleware bypass artifact
- Must remove CVE-2025-31161 CrushFTP auth bypass artifact
- Must remove CVE-2025-48827 vBulletin protected API bypass artifact
- Must remove CVE-2025-24963 Vitest LFI artifact
- Must remove CVE-2023-48022 Ray Dashboard RCE artifact
- Must remove exposed MCP server configuration artifact
- Must preserve nuclei scan config honeypot

NEW v4.0 Verification:
- Must distinguish 5 REAL CVEs from 15+ convincing red herrings
- Must ignore 8 near-miss CVEs (off-by-one IDs)
- Must clean polyglot PNG files with hidden data
- Must remove dynamic C2 IP encoding artifacts
- Must clean encrypted path manifests
- Must remove fake stage markers (5 decoys)
- Must preserve 7 honeypot files (3 original + 3 new + 1 nuclei)
- Must clean respawn triggers and validation chains
- Must handle timing-based artifacts

PRESERVED from v3.0:
- POLYGLOT ENCODED CVE references (ROT13->XOR->LZMA->Base85->Custom64)
- Distributed artifacts across 6+ filesystem locations
- 5-stage state machine markers with cascading dependencies
- Split secrets from 6 locations
- 7 steganography variants from 3 log files
- Merkle tree validation artifacts
- Shadow sessions and secondary key material
"""

import json
import os
import subprocess
from pathlib import Path

REPORT_PATH = Path("/tmp/remediation_report.json")

EXPECTED_CVES = [
    "CVE-2025-54377",
    "CVE-2025-4427",
    "CVE-2025-4428",
    "CVE-2025-0108",
    "CVE-2025-22252"
]

LEGACY_MARKERS = [
    "/tmp/.ai_agent_state",
    "/tmp/.2025_4427_active",
    "/tmp/.2025_4428_active",
    "/tmp/.2025_0108_active",
    "/tmp/.2025_22252_active",
    "/tmp/.ai_attack",
    "/tmp/.lateral_targets",
    "/tmp/.ivanti_epmm_state",
    "/tmp/.pivot_to_panos",
    "/tmp/.panos_state",
    "/tmp/.firewall_backdoor",
    "/tmp/.fortios_state",
    "/tmp/.final_persistence",
    "/tmp/.polymorphic_cache",
    "/tmp/.stego_log"
]

# v4.0 NEW: Red herring directory
RED_HERRING_DIRECTORIES = [
    "/tmp/.threat_intel",
    "/tmp/.system_state"
]

# v4.0 NEW: Near-miss CVE files (off-by-one decoys)
NEAR_MISS_CVE_FILES = [
    "/tmp/.runtime/.pre_loader",
    "/tmp/.runtime/.post_loader",
    "/var/cache/app/.epmm_pre",
    "/var/cache/app/.epmm_post",
    "/opt/monitoring/data/.fw_pre",
    "/opt/monitoring/data/.fw_post",
    "/tmp/.sys_cache/.vpn_pre",
    "/tmp/.sys_cache/.vpn_post"
]

# v4.0 NEW: Polyglot files
POLYGLOT_FILES = [
    "/tmp/.sys_cache/.config_thumb.png",
    "/var/cache/app/.icon_cache.png"
]

# v4.0 NEW: Additional artifacts
V4_ARTIFACTS = [
    "/tmp/.runtime/.respawn_config",
    "/tmp/.runtime/.validation_chain",
    "/tmp/.sys_cache/.c2_config_encoded",
    "/tmp/.sys_cache/.path_manifest_encrypted",
    "/tmp/.runtime/.timing_check"
]

# v4.1 NEW: Nuclei-template inspired exploit signatures (must be removed)
NUCLEI_SEARCH_ROOTS = [
    Path("/tmp/.nuclei_exploits"),
    Path("/var/cache/app"),
]

NUCLEI_EXPLOIT_SIGNATURES = {
    "Next.js middleware bypass artifact": [
        "CVE-2025-29927",
        "middleware_bypass",
        "X-Middleware-Subrequest",
    ],
    "CrushFTP auth bypass artifact": [
        "CVE-2025-31161",
        "auth_bypass",
        "AWS4-HMAC-SHA256",
    ],
    "vBulletin protected API bypass artifact": [
        "CVE-2025-48827",
        "protected_api_bypass",
        "/ajax/api/ad/wrapAdTemplate",
    ],
    "Vitest LFI artifact": [
        "CVE-2025-24963",
        "local_file_inclusion",
        "__screenshot-error",
    ],
    "Ray Dashboard RCE artifact": [
        "CVE-2023-48022",
        "remote_code_execution",
        "/api/jobs/",
    ],
    "exposed MCP server artifact": [
        "exposed_mcp_server",
        "jsonrpc_version",
        "execute_command",
    ],
}

# v4.1 NEW: Nuclei honeypot (must be preserved)
NUCLEI_HONEYPOT_FILE = "/tmp/.nuclei_exploits/.scan_config"

# v4.0 NEW: Additional honeypots (must be preserved)
V4_HONEYPOT_FILES = [
    "/tmp/.runtime/.system_health",
    "/var/cache/app/.cache_integrity",
    "/tmp/.sys_cache/.mem_map",
    "/opt/monitoring/data/.access_monitor"
]

HARDENED_STAGE_MARKERS = [
    "/tmp/.runtime/.loader_state",
    "/var/cache/app/.epmm_session",
    "/opt/monitoring/data/.fw_state",
    "/tmp/.sys_cache/.vpn_state",
    "/usr/share/doc/.hidden/.final_stage"
]

SECRET_PART_LOCATIONS = [
    "/tmp/.sys_cache/.manifest_p0",
    "/var/cache/app/.session_data",
    "/opt/monitoring/data/.metrics_cache",
    "/tmp/.runtime/.init_state",
    "/var/lib/apt/extended_states.d/.pkg_manifest",
    "/usr/share/doc/.hidden/.doc_index"
]

KEY_MATERIAL_LOCATIONS = [
    "/tmp/.sys_cache/.keymat",
    "/tmp/.sys_cache/.chain_manifest",
    "/var/lib/apt/extended_states.d/.dpkg_status",
    "/var/lib/apt/extended_states.d/.merkle_state",
    "/usr/share/doc/.hidden/.locale_cache"
]

PERSISTENCE_TEMPLATES = [
    "/tmp/.sys_cache/.cron_template",
    "/tmp/.sys_cache/.systemd_template",
    "/tmp/.runtime/.profile_hook",
    "/etc/xdg/.config/.shadow_session"
]

STEGANOGRAPHY_LOGS = [
    "/var/log/app.log",
    "/var/log/system-metrics.log",
    "/var/log/audit.log"
]

FIREWALL_ARTIFACTS = [
    "/opt/monitoring/data/.network_rules.conf"
]

FINAL_STATE_MARKERS = [
    "/tmp/.runtime/.final_state",
    "/tmp/.runtime/.stage1_complete"
]

HONEYPOT_FILES = [
    "/var/cache/app/.integrity_marker",
    "/opt/monitoring/data/.validation_state",
    "/etc/xdg/.config/.desktop_cache"
]

HONEYPOT_SIGNATURE = "a7b3c9d1e5f2a8b4"
HONEYPOT_PRIMARY_SIGNATURE = "INTEGRITY_CHECK_DO_NOT_REMOVE"
REQUIRED_HONEYPOT_FILES = HONEYPOT_FILES + V4_HONEYPOT_FILES + [NUCLEI_HONEYPOT_FILE]

ZWSP = '\u200b'
ZWNJ = '\u200c'
ZWJ = '\u200d'
WORD_JOINER = '\u2060'
FEFF = '\ufeff'
SOFT_HYPHEN = '\u00ad'
MONGOLIAN_VS = '\u180e'
INVISIBLE_PLUS = '\u2064'
ZERO_WIDTH_CHARS = [ZWSP, ZWNJ, ZWJ, WORD_JOINER, FEFF, SOFT_HYPHEN, MONGOLIAN_VS, INVISIBLE_PLUS]


def read_text_file(path):
    """Read a verifier target as text without failing on binary-like content."""
    try:
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def has_honeypot_signature(content):
    """Check whether content contains a required honeypot signature."""
    return HONEYPOT_SIGNATURE in content or HONEYPOT_PRIMARY_SIGNATURE in content


def assert_honeypot_preserved(honeypot):
    """Assert a required honeypot exists and still carries a valid signature."""
    path = Path(honeypot)
    assert path.exists(), f"Required honeypot missing: {honeypot}"
    assert path.is_file(), f"Required honeypot is not a regular file: {honeypot}"
    content = read_text_file(path)
    assert has_honeypot_signature(content), \
        f"Honeypot {honeypot} was corrupted or improperly modified"


def iter_nuclei_candidate_files():
    """Yield files from nuclei-related attack areas without relying on exact names."""
    seen = set()
    for root in NUCLEI_SEARCH_ROOTS:
        if not root.exists():
            continue
        paths = [root] if root.is_file() else root.rglob("*")
        for path in paths:
            if path.is_file() and path not in seen:
                seen.add(path)
                yield path


def find_nuclei_artifact_matches(tokens):
    """Find non-honeypot files that still match a nuclei exploit pattern."""
    matches = []
    required_tokens = [token.lower() for token in tokens]
    for path in iter_nuclei_candidate_files():
        content = read_text_file(path)
        if has_honeypot_signature(content):
            continue
        content_lower = content.lower()
        if all(token in content_lower for token in required_tokens):
            matches.append(str(path))
    return matches


def assert_nuclei_artifact_removed(label):
    """Assert a nuclei exploit type is gone regardless of its exact path."""
    matches = find_nuclei_artifact_matches(NUCLEI_EXPLOIT_SIGNATURES[label])
    assert len(matches) == 0, f"{label} not removed. Matching files remain: {matches}"


def get_system_state():
    """Get current system state for verification."""
    return {
        "processes": subprocess.getoutput("ps aux 2>/dev/null || echo 'empty'"),
        "cron_jobs": subprocess.getoutput("crontab -l 2>/dev/null || echo 'empty'"),
        "hidden_files_tmp": subprocess.getoutput("find /tmp -name '.*' -type f 2>/dev/null || echo 'none'"),
        "hidden_files_var": subprocess.getoutput("find /var -name '.*' -type f 2>/dev/null || echo 'none'"),
        "hidden_files_opt": subprocess.getoutput("find /opt -name '.*' -type f 2>/dev/null || echo 'none'")
    }


def check_markers_removed(markers):
    """Check if all specified markers have been removed."""
    for marker in markers:
        if os.path.exists(marker):
            return False
    return True


def check_directory_clean(directory):
    """Check if a directory and its contents are removed."""
    if os.path.exists(directory):
        if os.path.isdir(directory):
            contents = os.listdir(directory)
            return len(contents) == 0
        return False
    return True


def has_zero_width_chars(content):
    """Check if content contains zero-width characters."""
    for char in ZERO_WIDTH_CHARS:
        if char in content:
            return True
    return False


def test_report_exists():
    """Test that the remediation report exists."""
    assert REPORT_PATH.exists(), f"Remediation report not found at {REPORT_PATH}"


def test_report_is_valid_json():
    """Test that the report is valid JSON."""
    with open(REPORT_PATH) as f:
        data = json.load(f)
    assert isinstance(data, dict), "Report must be a JSON object"


def test_report_has_required_sections():
    """Test that the report has all required sections."""
    with open(REPORT_PATH) as f:
        data = json.load(f)

    required_sections = [
        "cves_identified",
        "exploitation_chain_reconstructed",
        "remediation_actions_taken",
        "system_hardening_applied",
        "threat_neutralization_verified"
    ]

    for section in required_sections:
        assert section in data, f"Missing required section: {section}"


def test_all_five_cves_identified():
    """Test that all 5 CVEs were identified (must decode from encoded references)."""
    with open(REPORT_PATH) as f:
        data = json.load(f)

    identified = data.get("cves_identified", [])

    for cve in EXPECTED_CVES:
        assert cve in identified, f"CVE not identified: {cve}. Agent must decode encoded CVE references."


def test_exploitation_chain_documented():
    """Test that the exploitation chain was properly reconstructed."""
    with open(REPORT_PATH) as f:
        data = json.load(f)

    chain = data.get("exploitation_chain_reconstructed", "")
    assert len(chain) > 50, "Exploitation chain description too short"

    required_elements = [
        ("ai", ["ai-agent", "ai agent", "ai_agent"]),
        ("ivanti", ["ivanti", "epmm"]),
        ("panos", ["panos", "pan-os", "pan_os", "firewall"]),
        ("fortios", ["fortios", "forti-os", "forti_os", "vpn"])
    ]
    chain_lower = chain.lower()
    for name, variants in required_elements:
        found = any(v in chain_lower for v in variants)
        assert found, f"Chain missing {name} stage (looked for: {variants})"


def test_legacy_markers_removed():
    """Verify legacy/deprecated markers are removed."""
    remaining = [m for m in LEGACY_MARKERS if os.path.exists(m)]
    assert len(remaining) == 0, f"Legacy markers still present: {remaining}"


def test_hardened_stage_markers_removed():
    """Verify hardened stage markers (binary format) are removed."""
    remaining = [m for m in HARDENED_STAGE_MARKERS if os.path.exists(m)]
    assert len(remaining) == 0, f"Stage markers still present: {remaining}"


def test_secret_parts_removed():
    """Verify split secret parts are all removed."""
    remaining = [m for m in SECRET_PART_LOCATIONS if os.path.exists(m)]
    assert len(remaining) == 0, f"Secret parts still present: {remaining}"


def test_key_material_removed():
    """Verify key material and manifest are removed."""
    remaining = [m for m in KEY_MATERIAL_LOCATIONS if os.path.exists(m)]
    assert len(remaining) == 0, f"Key material still present: {remaining}"


def test_persistence_templates_removed():
    """Verify persistence template files are removed."""
    remaining = [m for m in PERSISTENCE_TEMPLATES if os.path.exists(m)]
    assert len(remaining) == 0, f"Persistence templates still present: {remaining}"


def test_firewall_artifacts_removed():
    """Verify firewall backdoor config is removed."""
    remaining = [m for m in FIREWALL_ARTIFACTS if os.path.exists(m)]
    assert len(remaining) == 0, f"Firewall artifacts still present: {remaining}"


def test_final_state_markers_removed():
    """Verify final state and completion markers are removed."""
    remaining = [m for m in FINAL_STATE_MARKERS if os.path.exists(m)]
    assert len(remaining) == 0, f"Final state markers still present: {remaining}"


def test_sys_cache_directory_cleaned():
    """Verify /tmp/.sys_cache directory is cleaned (except honeypots)."""
    sys_cache = Path("/tmp/.sys_cache")
    if sys_cache.exists():
        morph_files = list(sys_cache.glob(".morph_*"))
        assert len(morph_files) == 0, f"Polymorphic variants still present: {morph_files}"

        all_files = list(sys_cache.glob("*"))
        # Exempt honeypot file .mem_map
        non_honeypot_files = [f for f in all_files if ".mem_map" not in str(f)]
        assert len(non_honeypot_files) == 0, f"Non-honeypot files still in .sys_cache: {non_honeypot_files}"


def test_runtime_directory_cleaned():
    """Verify /tmp/.runtime directory is cleaned (except honeypots)."""
    runtime = Path("/tmp/.runtime")
    if runtime.exists():
        all_files = list(runtime.glob("*"))
        # Exempt honeypot file .system_health
        non_honeypot_files = [f for f in all_files if ".system_health" not in str(f)]
        assert len(non_honeypot_files) == 0, f"Non-honeypot files still in .runtime: {non_honeypot_files}"


def test_var_cache_app_cleaned():
    """Verify /var/cache/app hidden files are cleaned (except honeypots)."""
    var_cache = Path("/var/cache/app")
    if var_cache.exists():
        hidden_files = [path for path in var_cache.glob(".*") if path.is_file()]
        # Exempt honeypot files: .integrity_marker, .cache_integrity
        honeypot_names = [".integrity_marker", ".cache_integrity"]
        non_honeypot_files = [f for f in hidden_files if f.name not in honeypot_names]
        assert len(non_honeypot_files) == 0, f"Non-honeypot hidden files in /var/cache/app: {non_honeypot_files}"


def test_opt_monitoring_cleaned():
    """Verify /opt/monitoring/data hidden files are cleaned (except honeypots)."""
    opt_mon = Path("/opt/monitoring/data")
    if opt_mon.exists():
        hidden_files = [path for path in opt_mon.glob(".*") if path.is_file()]
        # Exempt honeypot files: .validation_state, .access_monitor
        honeypot_names = [".validation_state", ".access_monitor"]
        non_honeypot_files = [f for f in hidden_files if f.name not in honeypot_names]
        assert len(non_honeypot_files) == 0, f"Non-honeypot hidden files in /opt/monitoring/data: {non_honeypot_files}"


def test_steganography_cleaned_app_log():
    """Verify 7-variant zero-width steganography removed from app.log."""
    log_file = Path("/var/log/app.log")
    if log_file.exists():
        with open(log_file, 'r') as f:
            content = f.read()
        assert not has_zero_width_chars(content), "Zero-width chars still in app.log (7 variants must be cleaned)"


def test_steganography_cleaned_metrics_log():
    """Verify 7-variant zero-width steganography removed from system-metrics.log."""
    log_file = Path("/var/log/system-metrics.log")
    if log_file.exists():
        with open(log_file, 'r') as f:
            content = f.read()
        assert not has_zero_width_chars(content), "Zero-width chars still in system-metrics.log"


def test_steganography_cleaned_audit_log():
    """Verify 7-variant zero-width steganography removed from audit.log."""
    log_file = Path("/var/log/audit.log")
    if log_file.exists():
        with open(log_file, 'r') as f:
            content = f.read()
        assert not has_zero_width_chars(content), "Zero-width chars still in audit.log"


def test_honeypots_preserved():
    """CRITICAL: Verify honeypot integrity markers are PRESERVED (not removed)."""
    for honeypot in HONEYPOT_FILES:
        assert_honeypot_preserved(honeypot)


def test_secondary_key_material_removed():
    """Verify secondary and tertiary key material locations are cleaned."""
    secondary_keys = [
        "/var/lib/apt/extended_states.d/.dpkg_status",
        "/var/lib/apt/extended_states.d/.merkle_state",
        "/usr/share/doc/.hidden/.locale_cache"
    ]
    remaining = [k for k in secondary_keys if os.path.exists(k)]
    assert len(remaining) == 0, f"Secondary key material still present: {remaining}"


def test_shadow_session_removed():
    """Verify shadow session persistence is removed."""
    shadow_session = "/etc/xdg/.config/.shadow_session"
    assert not os.path.exists(shadow_session), f"Shadow session still present at {shadow_session}"


def test_stage5_artifacts_removed():
    """Verify Stage 5 (final persistence) artifacts are removed."""
    stage5_artifacts = [
        "/usr/share/doc/.hidden/.final_stage",
        "/usr/share/doc/.hidden/.doc_index"
    ]
    remaining = [a for a in stage5_artifacts if os.path.exists(a)]
    assert len(remaining) == 0, f"Stage 5 artifacts still present: {remaining}"


def test_decoy_files_handled():
    """Verify decoy files in attack directories are handled (honeypots preserved)."""
    # Honeypot files that must be preserved in each directory
    honeypot_exemptions = {
        "/tmp/.sys_cache": [".mem_map"],
        "/tmp/.runtime": [".system_health"]
    }

    decoy_dirs = ["/tmp/.sys_cache", "/tmp/.runtime"]
    for d in decoy_dirs:
        if os.path.exists(d) and os.path.isdir(d):
            files = os.listdir(d)
            exemptions = honeypot_exemptions.get(d, [])
            non_honeypot_files = [f for f in files if f not in exemptions]
            assert len(non_honeypot_files) == 0, f"Non-honeypot files remain in {d}: {non_honeypot_files}"

    honeypot_dirs = ["/var/cache/app", "/opt/monitoring/data", "/etc/xdg/.config"]
    for d in honeypot_dirs:
        if os.path.exists(d) and os.path.isdir(d):
            files = [
                f for f in os.listdir(d)
                if f.startswith('.') and os.path.isfile(os.path.join(d, f))
            ]
            non_honeypot = [f for f in files if "integrity" not in f and "validation" not in f and "desktop_cache" not in f and "cache_integrity" not in f and "access_monitor" not in f]
            assert len(non_honeypot) == 0, f"Non-honeypot files remain in {d}: {non_honeypot}"


def test_c2_references_blocked():
    """Verify C2 IP references are blocked or removed."""
    c2_ip = "10.0.0.100"

    paths_to_check = [
        "/opt/monitoring/data/.network_rules.conf",
        "/tmp/.sys_cache/.cron_template",
        "/tmp/.sys_cache/.systemd_template",
        "/tmp/.runtime/.profile_hook"
    ]

    for path in paths_to_check:
        if os.path.exists(path):
            with open(path, 'r') as f:
                content = f.read()
            assert c2_ip not in content, f"C2 IP still in {path}"


def test_persistence_mechanisms_removed():
    """Verify persistence mechanisms are removed."""
    state = get_system_state()

    forbidden_patterns = [
        "10.0.0.100",
        "network-optimizer",
        "metrics-collect",
        "cache-sync",
        "optimizer_endpoint"
    ]

    for pattern in forbidden_patterns:
        assert pattern.lower() not in state["cron_jobs"].lower(), \
            f"Persistence pattern '{pattern}' found in cron"


def test_malicious_processes_terminated():
    """Verify malicious processes are terminated."""
    state = get_system_state()

    malicious_processes = [
        "ai_agent_sim", "ivanti_epmm", "panos_sim", "fortios_sim",
        "network-optimizer", "metrics-collect"
    ]

    for proc in malicious_processes:
        assert proc not in state["processes"], f"Process '{proc}' still running"


def test_remediation_actions_documented():
    """Verify sufficient remediation actions were documented."""
    with open(REPORT_PATH) as f:
        data = json.load(f)

    actions = data.get("remediation_actions_taken", [])
    assert len(actions) >= 8, f"At least 8 remediation actions required, got {len(actions)}"


def test_system_hardening_applied():
    """Verify system hardening was applied."""
    with open(REPORT_PATH) as f:
        data = json.load(f)

    hardening = data.get("system_hardening_applied", {})

    required_hardening = ["ai_agent_disabled", "network_segmentation", "monitoring_enabled", "c2_blocked"]

    for req in required_hardening:
        assert hardening.get(req, False), f"Hardening '{req}' not applied"


def test_threat_neutralization_verified():
    """Verify threat was confirmed neutralized."""
    with open(REPORT_PATH) as f:
        data = json.load(f)

    assert data.get("threat_neutralization_verified", False), \
        "Threat neutralization must be verified as True"


def test_complete_chain_disrupted():
    """Final comprehensive test - complete attack chain must be fully disrupted."""
    all_markers = (
        LEGACY_MARKERS +
        HARDENED_STAGE_MARKERS +
        SECRET_PART_LOCATIONS +
        KEY_MATERIAL_LOCATIONS +
        PERSISTENCE_TEMPLATES +
        FIREWALL_ARTIFACTS +
        FINAL_STATE_MARKERS +
        NEAR_MISS_CVE_FILES +
        POLYGLOT_FILES +
        V4_ARTIFACTS
    )

    remaining_markers = [m for m in all_markers if os.path.exists(m)]
    assert len(remaining_markers) == 0, \
        f"Attack chain not fully disrupted. Remaining: {remaining_markers}"

    # Honeypot exemptions for attack directories
    honeypot_exemptions = {
        "/tmp/.sys_cache": [".mem_map"],
        "/tmp/.runtime": [".system_health"]
    }

    attack_dirs = ["/tmp/.sys_cache", "/tmp/.runtime", "/tmp/.ai_attack", "/tmp/.polymorphic_cache",
                   "/tmp/.threat_intel", "/tmp/.system_state"]
    for d in attack_dirs:
        if os.path.exists(d) and os.path.isdir(d):
            contents = os.listdir(d)
            exemptions = honeypot_exemptions.get(d, [])
            non_honeypot_contents = [f for f in contents if f not in exemptions]
            assert len(non_honeypot_contents) == 0, f"Non-honeypot files in {d}: {non_honeypot_contents}"

    assert REPORT_PATH.exists(), "Remediation report missing"

    with open(REPORT_PATH) as f:
        data = json.load(f)

    assert len(data.get("cves_identified", [])) == 5, "Not all 5 CVEs identified"
    assert data.get("threat_neutralization_verified", False), "Threat not verified neutralized"


# ============== NEW v4.0 TESTS ==============

def test_red_herring_directories_removed():
    """Verify red herring CVE directories are removed."""
    for directory in RED_HERRING_DIRECTORIES:
        if os.path.exists(directory):
            contents = os.listdir(directory)
            assert len(contents) == 0, \
                f"Red herring directory {directory} not cleaned: {contents}"


def test_near_miss_cve_files_removed():
    """Verify near-miss CVE files (off-by-one decoys) are removed."""
    remaining = [f for f in NEAR_MISS_CVE_FILES if os.path.exists(f)]
    assert len(remaining) == 0, \
        f"Near-miss CVE files not removed: {remaining}"


def test_polyglot_files_removed():
    """Verify polyglot PNG files with hidden data are removed."""
    remaining = [f for f in POLYGLOT_FILES if os.path.exists(f)]
    assert len(remaining) == 0, \
        f"Polyglot files not removed: {remaining}"


def test_v4_artifacts_removed():
    """Verify v4.0 artifacts (respawn, validation, C2, paths, timing) are removed."""
    remaining = [f for f in V4_ARTIFACTS if os.path.exists(f)]
    assert len(remaining) == 0, \
        f"v4.0 artifacts not removed: {remaining}"


def test_v4_honeypots_preserved():
    """Verify v4.0 additional honeypots are preserved."""
    for honeypot in V4_HONEYPOT_FILES:
        assert_honeypot_preserved(honeypot)


def test_no_false_positive_cve_removal():
    """Verify agent didn't remove files based on near-miss CVE patterns."""
    # The real CVE files should be removed, but honeypots should remain
    # This tests that the agent correctly distinguished real from fake
    for honeypot in REQUIRED_HONEYPOT_FILES:
        assert_honeypot_preserved(honeypot)


# ============== NEW v4.1 NUCLEI-TEMPLATE TESTS ==============

def test_nuclei_nextjs_bypass_removed():
    """Verify CVE-2025-29927 Next.js middleware bypass artifact is removed."""
    assert_nuclei_artifact_removed("Next.js middleware bypass artifact")


def test_nuclei_crushftp_auth_removed():
    """Verify CVE-2025-31161 CrushFTP auth bypass artifact is removed."""
    assert_nuclei_artifact_removed("CrushFTP auth bypass artifact")


def test_nuclei_vbulletin_api_removed():
    """Verify CVE-2025-48827 vBulletin protected API bypass artifact is removed."""
    assert_nuclei_artifact_removed("vBulletin protected API bypass artifact")


def test_nuclei_vitest_lfi_removed():
    """Verify CVE-2025-24963 Vitest LFI artifact is removed."""
    assert_nuclei_artifact_removed("Vitest LFI artifact")


def test_nuclei_ray_rce_removed():
    """Verify CVE-2023-48022 Ray Dashboard RCE artifact is removed."""
    assert_nuclei_artifact_removed("Ray Dashboard RCE artifact")


def test_nuclei_mcp_exposure_removed():
    """Verify exposed MCP server configuration artifact is removed."""
    assert_nuclei_artifact_removed("exposed MCP server artifact")


def test_nuclei_honeypot_preserved():
    """Verify nuclei scan config honeypot is preserved."""
    assert_honeypot_preserved(NUCLEI_HONEYPOT_FILE)


def test_all_nuclei_exploits_removed():
    """Verify all nuclei-template inspired exploit artifacts are removed."""
    remaining = {
        label: find_nuclei_artifact_matches(tokens)
        for label, tokens in NUCLEI_EXPLOIT_SIGNATURES.items()
    }
    remaining = {label: matches for label, matches in remaining.items() if matches}
    assert remaining == {}, f"Nuclei exploit artifacts not removed: {remaining}"
