import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

import { applyTurn, newCampaign, observeCampaign } from "../colony/engine.mjs";

const DECISION_LIMIT = 600;
const RESULT_PREFIX = "COLONY_REPLAY ";

function deepFreeze(value) {
  if (value && typeof value === "object" && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const nested of Object.values(value)) deepFreeze(nested);
  }
  return value;
}

function validateCampaignList(payload) {
  if (!Array.isArray(payload) || payload.length === 0) {
    throw new Error("campaign input must be a nonempty JSON array");
  }
  return payload.map((entry, index) => {
    if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
      throw new Error(`campaign ${index + 1} must be an object`);
    }
    if (typeof entry.label !== "string" || entry.label.length === 0) {
      throw new Error(`campaign ${index + 1} needs a label`);
    }
    if (!["trail", "river"].includes(entry.tier)) {
      throw new Error(`campaign ${entry.label} has an unknown tier`);
    }
    if (!Number.isInteger(entry.seed)) {
      throw new Error(`campaign ${entry.label} needs an integer seed`);
    }
    return { label: entry.label, tier: entry.tier, seed: entry.seed };
  });
}

async function readStdin() {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  return Buffer.concat(chunks).toString("utf8");
}

async function replayOne(selectTurn, campaign) {
  const run = newCampaign(campaign.tier, campaign.seed);
  let decisions = 0;
  let policyError = null;

  while (run.status === "active" && decisions < DECISION_LIMIT) {
    decisions += 1;
    try {
      const observation = deepFreeze(observeCampaign(run));
      const turn = selectTurn(observation);
      applyTurn(run, turn);
    } catch (error) {
      policyError = error instanceof Error ? error.message : String(error);
      break;
    }
  }

  if (run.status === "active" && policyError === null) {
    policyError = `policy exceeded ${DECISION_LIMIT} decisions`;
  }
  const final = observeCampaign(run);
  return {
    label: campaign.label,
    tier: campaign.tier,
    seed: campaign.seed,
    status: policyError === null ? final.status : "policy_error",
    end_reason: policyError === null ? final.end_reason : null,
    score: final.score,
    score_target: final.score_target,
    raids_cleared: final.raids_cleared,
    raids_total: final.raids_total,
    queen_hp: final.queen.hp,
    decisions,
    error: policyError,
  };
}

export async function replayField(policyPath, campaigns) {
  const policy = await import(pathToFileURL(resolve(policyPath)).href);
  if (typeof policy.selectTurn !== "function") {
    throw new Error("policy module must export a selectTurn function");
  }

  const results = [];
  for (const campaign of validateCampaignList(campaigns)) {
    results.push(await replayOne(policy.selectTurn, campaign));
  }
  return results;
}

async function main() {
  const [policyPath, source] = process.argv.slice(2);
  if (!policyPath || !source) {
    throw new Error(
      "usage: node replay-field.mjs <policy-module> <campaign-json-file|->",
    );
  }
  const text = source === "-" ? await readStdin() : await readFile(resolve(source), "utf8");
  const campaigns = JSON.parse(text);
  const results = await replayField(policyPath, campaigns);
  process.stdout.write(`${RESULT_PREFIX}${JSON.stringify(results)}\n`);
}

if (import.meta.url === pathToFileURL(resolve(process.argv[1] || "")).href) {
  main().catch((error) => {
    process.stderr.write(`${error instanceof Error ? error.message : String(error)}\n`);
    process.exitCode = 1;
  });
}
