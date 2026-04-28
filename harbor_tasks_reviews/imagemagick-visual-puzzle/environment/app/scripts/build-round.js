#!/usr/bin/env node
const { buildRound } = require("../src/lib/build-round");

function readOutputDir(argv) {
  const marker = argv.indexOf("--output-dir");
  if (marker === -1 || !argv[marker + 1]) {
    throw new Error("missing --output-dir <absolute-path>");
  }
  return argv[marker + 1];
}

async function main() {
  const outputDir = readOutputDir(process.argv.slice(2));
  const manifest = await buildRound(outputDir);
  process.stdout.write(`${JSON.stringify(manifest, null, 2)}\n`);
}

main().catch((error) => {
  process.stderr.write(`${error.message}\n`);
  process.exit(1);
});
