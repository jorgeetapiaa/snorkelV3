"use strict";

/**
 * Minimal --key value parser for the CLI.
 * @param {string[]} argv
 */
function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (token.startsWith("--")) {
      const key = token.slice(2);
      out[key] = argv[i + 1];
      i += 1;
    }
  }
  return out;
}

module.exports = { parseArgs };
