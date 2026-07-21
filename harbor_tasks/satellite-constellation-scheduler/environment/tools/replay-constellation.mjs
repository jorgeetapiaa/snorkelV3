#!/usr/bin/env node
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

import { applyTurn, createMission, observeMission } from "../constellation/engine.mjs";

function deepFreeze(value) {
  if (value && typeof value === "object" && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const nested of Object.values(value)) deepFreeze(nested);
  }
  return value;
}

async function main() {
  const [playerPath, campaignPath] = process.argv.slice(2);
  if (!playerPath || !campaignPath) {
    throw new Error(
      "usage: node tools/replay-constellation.mjs PLAYER_MODULE CAMPAIGN_JSON",
    );
  }
  const campaign = JSON.parse(await readFile(resolve(campaignPath), "utf8"));
  const player = await import(pathToFileURL(resolve(playerPath)).href);
  if (typeof player.playTurn !== "function") {
    throw new Error("player module must export playTurn");
  }

  const state = createMission(campaign);
  while (state.status === "active") {
    const observation = deepFreeze(observeMission(state));
    const turn = player.playTurn(observation);
    applyTurn(state, turn);
  }

  const final = observeMission(state);
  process.stdout.write(
    `${JSON.stringify({
      mission_id: final.mission_id,
      status: final.status,
      end_reason: final.end_reason,
      score: final.score,
      link_score: final.link_score,
      mandatory_downlinked: final.mandatory_downlinked,
      mandatory_total: final.mandatory_total,
      epoch: final.epoch,
    })}\n`,
  );
  if (final.status !== "complete" || final.end_reason !== "fleet_victorious") {
    process.exitCode = 1;
  }
}

main().catch((error) => {
  process.stderr.write(`${error instanceof Error ? error.message : String(error)}\n`);
  process.exitCode = 1;
});
