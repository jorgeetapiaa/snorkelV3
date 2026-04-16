"use strict";

const LEVELS = { debug: 0, info: 1, warn: 2, error: 3 };
const currentLevel = LEVELS[process.env.LOG_LEVEL || "info"] ?? LEVELS.info;

function _log(level, ...args) {
  if (LEVELS[level] >= currentLevel) {
    const prefix = `[${level.toUpperCase()}]`;
    console.error(prefix, ...args);
  }
}

module.exports = {
  debug: (...args) => _log("debug", ...args),
  info: (...args) => _log("info", ...args),
  warn: (...args) => _log("warn", ...args),
  error: (...args) => _log("error", ...args),
};
