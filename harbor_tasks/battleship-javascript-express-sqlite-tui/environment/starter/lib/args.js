"use strict";

/**
 * Parse command-line arguments into a key-value object.
 * Supports --key value pairs.
 *
 * @param {string[]} argv - The argument list (e.g. process.argv.slice(2)).
 * @returns {Object<string, string>}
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
