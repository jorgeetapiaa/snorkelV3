const { loadSettings } = require("./settings_loader");
const { migrateLegacy } = require("./settings_migrator");
const { applyPolicy, applyEnvOverrides } = require("./policy");

function _parseEnvText(envText) {
  if (!envText) return {};
  return JSON.parse(envText);
}

function resolveEffectiveSettings(settingsText, envText = "") {
  const raw = loadSettings(settingsText);
  const migrated = migrateLegacy(raw);
  const withPolicy = applyPolicy(migrated);
  const envObj = _parseEnvText(envText);
  return applyEnvOverrides(withPolicy, envObj);
}

module.exports = {
  resolveEffectiveSettings,
};
