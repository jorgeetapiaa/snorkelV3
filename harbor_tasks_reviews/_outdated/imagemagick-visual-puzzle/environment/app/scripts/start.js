#!/usr/bin/env node
const { startServer } = require("../src/server");

function readPort(argv) {
  const marker = argv.indexOf("--port");
  if (marker === -1) {
    return 3000;
  }
  const rawPort = Number(argv[marker + 1]);
  if (!Number.isInteger(rawPort) || rawPort <= 0) {
    throw new Error("invalid --port value");
  }
  return rawPort;
}

try {
  startServer(readPort(process.argv.slice(2)));
} catch (error) {
  process.stderr.write(`${error.message}\n`);
  process.exit(1);
}
