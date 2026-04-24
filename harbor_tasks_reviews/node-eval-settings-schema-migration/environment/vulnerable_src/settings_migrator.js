/**
 * Legacy compatibility bridge.
 */

function migrateLegacy(input) {
  const out = { ...input };

  if (Object.prototype.hasOwnProperty.call(out, "uiTheme")) {
    out.theme = out.uiTheme;
    delete out.uiTheme;
  }
  if (Object.prototype.hasOwnProperty.call(out, "refreshSeconds")) {
    out.refreshIntervalSec = out.refreshSeconds;
    delete out.refreshSeconds;
  }

  const telemetry = out.telemetry || {};
  if (Object.prototype.hasOwnProperty.call(out, "telemetryEnabled")) {
    telemetry.enabled = out.telemetryEnabled;
    delete out.telemetryEnabled;
  }
  if (Object.prototype.hasOwnProperty.call(out, "telemetrySampleRate")) {
    telemetry.sampleRate = out.telemetrySampleRate;
    delete out.telemetrySampleRate;
  }
  out.telemetry = telemetry;

  return out;
}

module.exports = {
  migrateLegacy,
};
