#!/usr/bin/env node
import { pathToFileURL } from "node:url";
import readline from "node:readline";

if (process.argv.length !== 3) {
  process.stderr.write("usage: player-host PLAYER_MODULE\n");
  process.exit(2);
}

function deepFreeze(value) {
  if (value && typeof value === "object" && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const nested of Object.values(value)) deepFreeze(nested);
  }
  return value;
}

const moduleUrl = `${pathToFileURL(process.argv[2]).href}?host=${Date.now()}`;
const player = await import(moduleUrl);
if (typeof player.playTurn !== "function") {
  process.stderr.write("player module must export playTurn\n");
  process.exit(2);
}

const reader = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of reader) {
  if (!line.trim()) continue;
  try {
    const observation = deepFreeze(JSON.parse(line));
    const turn = player.playTurn(observation);
    process.stdout.write(`${JSON.stringify(turn)}\n`);
  } catch (error) {
    process.stderr.write(`${error instanceof Error ? error.message : String(error)}\n`);
    process.exitCode = 1;
    break;
  }
}
