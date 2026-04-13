#!/usr/bin/env node

const blessed = require("blessed");
const { parseArgs } = require("./lib/args");
const { USAGE, DEMO_NOT_IMPLEMENTED } = require("./lib/messages");

function blessedTuiPrimitivesAvailable() {
  return (
    typeof blessed.screen === "function" && typeof blessed.box === "function"
  );
}

if (!blessedTuiPrimitivesAvailable()) {
  console.error("blessed screen/box API unavailable");
  process.exit(1);
}

// TODO: implement runDemo — register players, create/join, place ships, fire via API,
// then use ./lib/grid.js, ./lib/display.js, and ./lib/demo-runner.js as needed.

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.demo !== undefined || process.argv.includes("--demo")) {
    console.error(DEMO_NOT_IMPLEMENTED);
    process.exit(1);
  }
  console.error(USAGE);
  process.exit(1);
}

main().catch((err) => {
  console.error(err && err.stack ? err.stack : String(err));
  process.exit(1);
});
