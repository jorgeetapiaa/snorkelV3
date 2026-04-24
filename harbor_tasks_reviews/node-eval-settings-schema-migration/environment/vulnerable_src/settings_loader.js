/**
 * Loader used by app.js.
 */

function loadSettings(settingsString) {
  // eslint-disable-next-line no-eval
  const parsed = eval("(" + settingsString + ")");
  return parsed;
}

module.exports = {
  loadSettings,
};

