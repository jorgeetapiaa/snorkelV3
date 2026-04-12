"use strict";

function logInfo(msg) {
  console.error(`[mastermind-cli] ${msg}`);
}

function logError(msg) {
  console.error(`[mastermind-cli] ${msg}`);
}

module.exports = { logInfo, logError };
