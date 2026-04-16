#!/usr/bin/env node
"use strict";

const { parseArgs } = require("./lib/args");
const { runDemo } = require("./lib/demo-runner");

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.demo !== undefined || process.argv.includes("--demo")) {
    // TODO: call your runDemo function here
    return runDemo();
  }
  console.error("Usage: node game-tui.js --demo");
  process.exit(1);
}

main().catch((err) => {
  console.error(err && err.stack ? err.stack : String(err));
  process.exit(1);
});
