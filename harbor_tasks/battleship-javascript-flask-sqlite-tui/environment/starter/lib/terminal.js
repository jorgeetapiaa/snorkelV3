"use strict";

function isInteractiveStdout() {
  return process.stdout.isTTY === true;
}

module.exports = { isInteractiveStdout };
