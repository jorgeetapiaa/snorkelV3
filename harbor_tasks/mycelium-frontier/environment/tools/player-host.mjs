#!/usr/bin/env node
import { pathToFileURL } from "node:url";

if (process.argv.length !== 3) {
  process.stderr.write("usage: player-host PLAYER_MODULE\n");
  process.exit(2);
}

try {
  let input = "";
  for await (const chunk of process.stdin) input += chunk;
  const campaign = JSON.parse(input);
  const moduleUrl = `${pathToFileURL(process.argv[2]).href}?host=${Date.now()}`;
  const player = await import(moduleUrl);
  if (typeof player.planSeason !== "function") {
    throw new Error("player module must export planSeason");
  }
  const plan = await player.planSeason(structuredClone(campaign));
  process.stdout.write(`${JSON.stringify(plan)}\n`);
} catch (error) {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
}
