#!/bin/bash
set -euo pipefail

cd /app
tar xzf vulnerable_project.tar.gz

cat > /app/project/settings_loader.js <<'EOF'
function _throwParse(detail) {
  throw new Error("E_PARSE:" + detail);
}

function _isPlainObject(v) {
  if (v === null || typeof v !== "object" || Array.isArray(v)) return false;
  return Object.getPrototypeOf(v) === Object.prototype;
}

function loadSettings(settingsString) {
  if (typeof settingsString !== "string") {
    _throwParse("settings text must be a string");
  }

  let parsed;
  try {
    parsed = JSON.parse(settingsString);
  } catch (_) {
    _throwParse("invalid JSON");
  }

  if (!_isPlainObject(parsed)) {
    _throwParse("root must be a plain object");
  }
  return parsed;
}

module.exports = {
  loadSettings,
};
EOF

cat > /app/project/settings_migrator.js <<'EOF'
const TOP_LEVEL_ALLOWED = new Set([
  "theme",
  "refreshIntervalSec",
  "telemetry",
  "uiTheme",
  "refreshSeconds",
  "telemetryEnabled",
  "telemetrySampleRate",
]);

function _isPlainObject(v) {
  if (v === null || typeof v !== "object" || Array.isArray(v)) return false;
  return Object.getPrototypeOf(v) === Object.prototype;
}

function _rejectUnknownTopLevelKeys(raw) {
  for (const key of Object.keys(raw)) {
    if (!TOP_LEVEL_ALLOWED.has(key)) {
      throw new Error("E_UNKNOWN_KEY:" + key);
    }
  }
}

function migrateLegacy(rawInput) {
  if (!_isPlainObject(rawInput)) {
    throw new Error("E_SCHEMA:settings must be an object");
  }

  _rejectUnknownTopLevelKeys(rawInput);

  const out = {};
  out.theme =
    Object.prototype.hasOwnProperty.call(rawInput, "theme")
      ? rawInput.theme
      : rawInput.uiTheme;

  out.refreshIntervalSec =
    Object.prototype.hasOwnProperty.call(rawInput, "refreshIntervalSec")
      ? rawInput.refreshIntervalSec
      : rawInput.refreshSeconds;

  const telemetry = Object.prototype.hasOwnProperty.call(rawInput, "telemetry")
    ? rawInput.telemetry
    : {};

  if (!_isPlainObject(telemetry)) {
    throw new Error("E_TYPE:telemetry must be an object");
  }

  out.telemetry = {
    enabled: Object.prototype.hasOwnProperty.call(rawInput, "telemetryEnabled")
      ? rawInput.telemetryEnabled
      : telemetry.enabled,
    sampleRate: Object.prototype.hasOwnProperty.call(rawInput, "telemetrySampleRate")
      ? rawInput.telemetrySampleRate
      : telemetry.sampleRate,
  };

  return out;
}

module.exports = {
  migrateLegacy,
};
EOF

cat > /app/project/policy.js <<'EOF'
function _isPlainObject(v) {
  if (v === null || typeof v !== "object" || Array.isArray(v)) return false;
  return Object.getPrototypeOf(v) === Object.prototype;
}

function _mustBoolean(value, field) {
  if (typeof value !== "boolean") {
    throw new Error("E_TYPE:" + field + " must be boolean");
  }
}

function _mustFiniteNumber(value, field) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new Error("E_TYPE:" + field + " must be a finite number");
  }
}

function _mustInteger(value, field) {
  _mustFiniteNumber(value, field);
  if (!Number.isInteger(value)) {
    throw new Error("E_TYPE:" + field + " must be integer");
  }
}

function applyPolicy(config) {
  if (!_isPlainObject(config)) {
    throw new Error("E_SCHEMA:config must be an object");
  }

  if (!["light", "dark"].includes(config.theme)) {
    throw new Error("E_SCHEMA:theme must be light or dark");
  }

  _mustInteger(config.refreshIntervalSec, "refreshIntervalSec");
  if (config.refreshIntervalSec < 1 || config.refreshIntervalSec > 3600) {
    throw new Error("E_RANGE:refreshIntervalSec out of range");
  }

  if (!_isPlainObject(config.telemetry)) {
    throw new Error("E_TYPE:telemetry must be object");
  }

  _mustBoolean(config.telemetry.enabled, "telemetry.enabled");
  _mustFiniteNumber(config.telemetry.sampleRate, "telemetry.sampleRate");
  if (config.telemetry.sampleRate < 0 || config.telemetry.sampleRate > 1) {
    throw new Error("E_RANGE:telemetry.sampleRate out of range");
  }

  return {
    theme: config.theme,
    refreshIntervalSec: config.refreshIntervalSec,
    telemetry: {
      enabled: config.telemetry.enabled,
      sampleRate: config.telemetry.sampleRate,
    },
  };
}

function applyEnvOverrides(config, envObj) {
  const out = {
    theme: config.theme,
    refreshIntervalSec: config.refreshIntervalSec,
    telemetry: {
      enabled: config.telemetry.enabled,
      sampleRate: config.telemetry.sampleRate,
    },
  };

  if (envObj.APP_THEME !== undefined) {
    out.theme = envObj.APP_THEME;
  }
  if (envObj.APP_REFRESH_INTERVAL_SEC !== undefined) {
    const parsed = Number(envObj.APP_REFRESH_INTERVAL_SEC);
    if (!Number.isFinite(parsed) || !Number.isInteger(parsed)) {
      throw new Error("E_TYPE:APP_REFRESH_INTERVAL_SEC must coerce to integer");
    }
    out.refreshIntervalSec = parsed;
  }
  if (envObj.APP_TELEMETRY_ENABLED !== undefined) {
    if (envObj.APP_TELEMETRY_ENABLED === "true") out.telemetry.enabled = true;
    else if (envObj.APP_TELEMETRY_ENABLED === "false") out.telemetry.enabled = false;
    else throw new Error("E_TYPE:APP_TELEMETRY_ENABLED must be true or false");
  }
  if (envObj.APP_TELEMETRY_SAMPLE_RATE !== undefined) {
    const parsed = Number(envObj.APP_TELEMETRY_SAMPLE_RATE);
    if (!Number.isFinite(parsed)) {
      throw new Error("E_TYPE:APP_TELEMETRY_SAMPLE_RATE must coerce to number");
    }
    out.telemetry.sampleRate = parsed;
  }

  return applyPolicy(out);
}

module.exports = {
  applyPolicy,
  applyEnvOverrides,
};
EOF

cat > /app/project/app.js <<'EOF'
const { loadSettings } = require("./settings_loader");
const { migrateLegacy } = require("./settings_migrator");
const { applyPolicy, applyEnvOverrides } = require("./policy");

function _parseEnvText(envText) {
  if (envText === "" || envText === undefined) return {};
  if (typeof envText !== "string") throw new Error("E_PARSE:env text must be a string");

  let parsed;
  try {
    parsed = JSON.parse(envText);
  } catch (_) {
    throw new Error("E_PARSE:env JSON invalid");
  }
  if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error("E_PARSE:env must be an object");
  }
  return parsed;
}

function resolveEffectiveSettings(settingsText, envText = "") {
  const loaded = loadSettings(settingsText);
  const migrated = migrateLegacy(loaded);
  const policyChecked = applyPolicy(migrated);
  const envObj = _parseEnvText(envText);
  return applyEnvOverrides(policyChecked, envObj);
}

module.exports = {
  resolveEffectiveSettings,
};
EOF

