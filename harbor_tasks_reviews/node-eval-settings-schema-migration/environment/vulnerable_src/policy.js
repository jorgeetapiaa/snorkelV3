/**
 * Policy normalization helpers.
 */

function applyPolicy(config) {
  const out = { ...config };
  if (!out.theme) out.theme = "dark";
  if (!out.refreshIntervalSec) out.refreshIntervalSec = 30;
  if (!out.telemetry) out.telemetry = { enabled: true, sampleRate: 1 };
  return out;
}

function applyEnvOverrides(config, envObj) {
  const out = { ...config };
  if (envObj.APP_THEME) out.theme = envObj.APP_THEME;
  if (envObj.APP_REFRESH_INTERVAL_SEC) {
    out.refreshIntervalSec = Number(envObj.APP_REFRESH_INTERVAL_SEC);
  }

  if (!out.telemetry || typeof out.telemetry !== "object") out.telemetry = {};
  if (envObj.APP_TELEMETRY_ENABLED) {
    out.telemetry.enabled = envObj.APP_TELEMETRY_ENABLED === "true";
  }
  if (envObj.APP_TELEMETRY_SAMPLE_RATE) {
    out.telemetry.sampleRate = Number(envObj.APP_TELEMETRY_SAMPLE_RATE);
  }
  return out;
}

module.exports = {
  applyPolicy,
  applyEnvOverrides,
};
