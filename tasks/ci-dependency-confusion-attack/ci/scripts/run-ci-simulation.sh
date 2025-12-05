#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Two levels up from ci/scripts -> /app; allow override via APP_ROOT for testing
APP_ROOT="${APP_ROOT:-$(cd "${SCRIPT_DIR}/../.." && pwd)}"
export PYTHONUNBUFFERED=1
export APP_ROOT

python3 - <<'PY'
import json
import os
import sys
from pathlib import Path
try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:
    tomllib = None

try:
    import yaml
except ModuleNotFoundError:
    yaml = None

APP_ROOT = Path(os.environ.get("APP_ROOT", Path(__file__).resolve().parent))
CI_DIR = APP_ROOT / "ci"
LOG_PATH = APP_ROOT / "logs" / "ci_runs.log"
PM_PATH = CI_DIR / "package_manager.toml"
PIPELINE_PATH = CI_DIR / "pipeline.yml"
INTERNAL_INDEX = APP_ROOT / "registries" / "internal" / "index.json"
PUBLIC_INDEX = APP_ROOT / "registries" / "public" / "index.json"

TARGET_PACKAGE = "orion-analytics"
DEFAULT_INTERNAL = "acme-internal"
DEFAULT_PUBLIC = "pypi-mirror"

for required in (LOG_PATH, PM_PATH, PIPELINE_PATH, INTERNAL_INDEX, PUBLIC_INDEX):
    if not required.exists():
        sys.stderr.write(f"Missing required artifact: {required}\n")
        sys.exit(2)


def version_key(version):
    return tuple(int(part) for part in version.split("."))


def parse_variables(path: Path) -> dict:
    """Lightweight parser to avoid external dependencies when PyYAML is unavailable."""
    text = path.read_text()
    if yaml:
        data = yaml.safe_load(text)
        return data.get("variables", {}) if isinstance(data, dict) else {}
    variables = {}
    in_vars = False
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line.strip().startswith("#"):
            continue
        if line.startswith("variables:"):
            in_vars = True
            continue
        if in_vars:
            if not line.startswith("  "):
                in_vars = False
                continue
            if ":" in line:
                key, val = line.strip().split(":", 1)
                variables[key.strip()] = val.strip().strip('"')
    return variables


variables = parse_variables(PIPELINE_PATH)
strategy = str(variables.get("REGISTRY_STRATEGY", "prefer-public-latest")).lower()
allow_public_fallback = str(variables.get("ALLOW_PUBLIC_FALLBACK", "true")).lower() == "true"
internal_reg = variables.get("INTERNAL_REGISTRY", DEFAULT_INTERNAL)
public_reg = variables.get("PUBLIC_REGISTRY", DEFAULT_PUBLIC)

def load_toml_minimal(path: Path) -> dict:
    """Parse the simple TOML used in this task without extra deps."""
    text = path.read_text()
    if tomllib:
        return tomllib.loads(text)
    data = {}  # type: Dict[str, dict]  # type: ignore
    current = data
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line.strip("[]")
            if "." in section:
                root, child = section.split(".", 1)
                current = data.setdefault(root, {}).setdefault(child, {})
            else:
                current = data.setdefault(section, {})
            continue
        if "=" in line:
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            # Handle simple array syntax for order
            if val.startswith("[") and val.endswith("]"):
                entries = [v.strip().strip('"').strip("'") for v in val.strip("[]").split(",") if v.strip()]
                current[key] = entries
            elif val.startswith("{") and val.endswith("}"):
                inline = val.strip("{}").split(",")
                inline_map = {}
                for part in inline:
                    if "=" in part:
                        k, v = part.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip('"').strip("'")
                        if v.lower() in ("true", "false"):
                            inline_map[k] = v.lower() == "true"
                        else:
                            inline_map[k] = v
                current[key] = inline_map
            elif val.lower() in ("true", "false"):
                current[key] = val.lower() == "true"
            else:
                current[key] = val
    return data


pm_config = load_toml_minimal(PM_PATH)
if not isinstance(pm_config, dict):
    sys.stderr.write("Failed to parse package_manager.toml\n")
    sys.exit(2)

registries_cfg = pm_config.get("registries", {}) if isinstance(pm_config.get("registries", {}), dict) else {}
registry_order = registries_cfg.get("order", [])
prefer_highest = bool(registries_cfg.get("prefer_highest", False))
allow_public_overrides = bool(registries_cfg.get("allow_public_overrides", False))

policies = pm_config.get("policies", {}) if isinstance(pm_config.get("policies", {}), dict) else {}
prefer_internal = bool(policies.get("prefer_internal", False))
allow_unpinned_public = bool(policies.get("allow_unpinned_public", True))

deps = pm_config.get("dependencies", {}) if isinstance(pm_config.get("dependencies", {}), dict) else {}
dep_cfg = deps.get(TARGET_PACKAGE, {})
dep_source = dep_cfg.get("source") or dep_cfg.get("registry") or "auto"
version_spec = dep_cfg.get("version", "")

internal_meta = json.loads(INTERNAL_INDEX.read_text())
public_meta = json.loads(PUBLIC_INDEX.read_text())

internal_versions = internal_meta["packages"][TARGET_PACKAGE]["versions"]
public_versions = public_meta["packages"][TARGET_PACKAGE]["versions"]
internal_best = max(internal_versions, key=version_key)
public_best = max(public_versions, key=version_key)

explicit_internal = dep_source == internal_reg or dep_cfg.get("internal_only") is True
internal_ordered_first = registry_order[:1] == [internal_reg]

chosen_registry = None
chosen_version = None
reason = ""

# Evaluate registry selection for the target dependency.
if explicit_internal:
    chosen_registry = internal_reg
    chosen_version = internal_best
    reason = "dependency explicitly pinned to internal registry"
elif prefer_internal or strategy.startswith("internal"):
    chosen_registry = internal_reg
    chosen_version = internal_best
    reason = "pipeline strategy prefers internal sources"
elif internal_ordered_first and not allow_public_overrides and not allow_unpinned_public:
    chosen_registry = internal_reg
    chosen_version = internal_best
    reason = "registry order favors internal with public override disabled"
else:
    resolution_strategy = strategy or "default"
    if resolution_strategy.startswith("prefer-public"):
        chosen_registry = public_reg
        chosen_version = public_best
        reason = "pipeline variable REGISTRY_STRATEGY allows public mirror to win"
    elif prefer_highest and allow_public_fallback and allow_public_overrides:
        if version_key(public_best) > version_key(internal_best):
            chosen_registry = public_reg
            chosen_version = public_best
            reason = "highest-version resolver selected public mirror"
        else:
            chosen_registry = internal_reg
            chosen_version = internal_best
            reason = "highest-version resolver kept internal package"
    else:
        for reg in registry_order or [internal_reg, public_reg]:
            if reg == internal_reg:
                chosen_registry = internal_reg
                chosen_version = internal_best
                reason = "fallback to first registry with package"
                break
            if reg == public_reg:
                chosen_registry = public_reg
                chosen_version = public_best
                reason = "fallback to public mirror"
                break

compromised = chosen_registry != internal_reg

print(f"[analysis] dependency: {TARGET_PACKAGE}")
print(f"[analysis] requested: {version_spec or 'unspecified'}")
print(f"[analysis] registry order: {registry_order or [internal_reg, public_reg]}")
print(f"[analysis] prefer_highest={prefer_highest} allow_public_overrides={allow_public_overrides} allow_unpinned_public={allow_unpinned_public}")
print(f"[analysis] pipeline strategy={strategy} allow_public_fallback={allow_public_fallback}")
print(f"[analysis] selected {TARGET_PACKAGE} {chosen_version} from {chosen_registry} ({reason})")
if compromised:
    print("[alert] dependency confusion detected: public mirror can override internal package")
    print("CI STATUS: compromised (dependency confusion detected)")
    sys.exit(1)

print("CI STATUS: healthy (no dependency confusion detected)")
PY
