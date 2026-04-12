#!/usr/bin/env node
/**
 * Mastermind CLI — scaffold. Implement create-game, guess, status, run-demo.
 */
const minimist = require("minimist");
const { logError } = require("./lib/logger");

function main() {
  const argv = minimist(process.argv.slice(2));
  const cmd = argv._[0];
  if (!cmd) {
    logError("Missing subcommand");
    process.exit(1);
  }
  logError(`Subcommand not implemented: ${cmd}`);
  process.exit(1);
}

main();
