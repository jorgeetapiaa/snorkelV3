#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/lab-controller.mjs" <<'JS'
import readline from "node:readline";

const responseSignals = {
  folding: "protein_misfolding",
  barrier: "membrane_leak",
  immune: "foreign_dna",
  dormancy: "atp_debt",
};
const responses = Object.keys(responseSignals);
const history = Object.fromEntries(responses.map((name) => [name, 0]));

function assayTotal(observation) {
  return Object.values(observation.assay).reduce((sum, value) => sum + value, 0);
}

function projectedDamage(observation, response, commitment, mode, edited) {
  const values = Object.values(observation.assay);
  const total = values.reduce((sum, value) => sum + value, 0);
  const primary = observation.assay[responseSignals[response]];
  const level = observation.adaptations[response] + (edited === response ? 1 : 0);
  const modeBonus = { contain: 6, sample: 2, propagate: 0 }[mode];
  const burden = 2 * total + Math.max(...values);
  const shield =
    4 +
    modeBonus +
    commitment * (1 + level) +
    2 * primary +
    Math.floor((total - primary) / 3) +
    level * primary;
  return Math.max(0, burden - shield);
}

function chooseResponse(observation) {
  for (const response of responses) {
    history[response] += observation.assay[responseSignals[response]];
  }
  return responses.reduce((best, response) => {
    const signal = observation.assay[responseSignals[response]];
    const bestSignal = observation.assay[responseSignals[best]];
    if (signal !== bestSignal) return signal > bestSignal ? response : best;
    const level = observation.adaptations[response];
    const bestLevel = observation.adaptations[best];
    if (level !== bestLevel) return level > bestLevel ? response : best;
    return history[response] > history[best] ? response : best;
  });
}

function chooseEdit(observation, response) {
  const affordable = responses.filter(
    (name) => observation.legal.edit_costs[name] <= observation.stores.evidence,
  );
  if (affordable.includes(response)) return response;
  if (affordable.length === 0) return null;
  return affordable.reduce((best, name) =>
    history[name] > history[best] ? name : best,
  );
}

function leastCommitment(observation, response, mode, edit, targetDamage) {
  for (let amount = 0; amount <= observation.legal.commitment_max; amount += 1) {
    if (projectedDamage(observation, response, amount, mode, edit) <= targetDamage) {
      return amount;
    }
  }
  return observation.legal.commitment_max;
}

function decide(observation) {
  const response = chooseResponse(observation);
  const edit = chooseEdit(observation, response);
  const maximum = observation.legal.commitment_max;
  const sampleDamage = projectedDamage(
    observation,
    response,
    maximum,
    "sample",
    edit,
  );
  const propagateDamage = projectedDamage(
    observation,
    response,
    maximum,
    "propagate",
    edit,
  );
  const { integrity, population, diversity } = observation.culture;
  const { energy, evidence } = observation.stores;
  const activeSignals = Object.values(observation.assay).filter(
    (value) => value >= 3,
  ).length;

  let mode;
  if (integrity < 42 || population < 22) {
    mode = "contain";
  } else if (diversity < 28 && sampleDamage <= 8) {
    mode = "sample";
  } else if (energy <= 5 && diversity > 24 && propagateDamage <= 13) {
    mode = "propagate";
  } else if (
    population > 28 &&
    diversity < 97 &&
    sampleDamage <= 8 &&
    (evidence < 7 || activeSignals > 1 || observation.generation % 4 === 0)
  ) {
    mode = "sample";
  } else if (energy <= 6 && diversity > 24) {
    mode = "propagate";
  } else {
    mode = "contain";
  }

  const targetDamage = mode === "contain" ? 1 : mode === "sample" ? 8 : 13;
  const commitment =
    mode === "propagate"
      ? maximum
      : leastCommitment(observation, response, mode, edit, targetDamage);
  return {
    type: "action",
    turn_id: observation.turn_id,
    mode,
    response,
    commitment,
    edit,
  };
}

const input = readline.createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

input.on("line", (line) => {
  if (!line.trim()) return;
  const observation = JSON.parse(line);
  const action = decide(observation);
  process.stdout.write(`${JSON.stringify(action)}\n`);
});

input.on("close", () => {
  process.exitCode = 0;
});
JS

chmod +x "$APP_DIR/lab-controller.mjs"
