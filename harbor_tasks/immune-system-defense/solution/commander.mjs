import { spawnSync } from "node:child_process";

const IMMUNE = process.env.IMMUNE_BIN ?? "/app/bin/immune";

const COUNTER = { bacteria: "antibody", virus: "cytotoxic", parasite: "phagocyte" };

function command(args) {
  const result = spawnSync("node", [IMMUNE, ...args], { encoding: "utf8" });
  if (result.status !== 0) {
    throw new Error(`immune ${args.join(" ")} failed: ${result.stderr || result.stdout}`);
  }
  return JSON.parse(result.stdout);
}

function tryCommand(args) {
  const result = spawnSync("node", [IMMUNE, ...args], { encoding: "utf8" });
  if (result.status !== 0) return null;
  return JSON.parse(result.stdout);
}

function counts(state) {
  const result = { antibody: 0, phagocyte: 0, cytotoxic: 0 };
  for (const slot of state.slots) {
    if (slot.cell) result[slot.cell.type] += 1;
  }
  return result;
}

function threats(state) {
  const result = { bacteria: 0, virus: 0, parasite: 0 };
  for (const group of state.next_wave?.groups ?? []) {
    result[group.type] += group.count;
  }
  return result;
}

function desiredMix(state) {
  const total = state.slots.length;
  const threat = threats(state);
  const base = Math.floor(total / 3);
  const want = { antibody: base, cytotoxic: base, phagocyte: base };
  const order = [
    ["antibody", threat.bacteria],
    ["cytotoxic", threat.virus],
    ["phagocyte", threat.parasite],
  ].sort((left, right) => right[1] - left[1]);
  let remaining = total - base * 3;
  let index = 0;
  while (remaining > 0) {
    want[order[index % order.length][0]] += 1;
    remaining -= 1;
    index += 1;
  }
  return want;
}

function neededType(state) {
  const current = counts(state);
  const want = desiredMix(state);
  let best = null;
  let bestDeficit = 0;
  for (const type of ["antibody", "cytotoxic", "phagocyte"]) {
    const deficit = want[type] - current[type];
    if (deficit > bestDeficit) {
      bestDeficit = deficit;
      best = type;
    }
  }
  return best;
}

function bestEmptySlot(state) {
  const positions = state.slots
    .filter((slot) => slot.cell)
    .map((slot) => slot.position);
  const center = (state.vessel_length - 1) / 2;
  let best = null;
  let bestScore = -Infinity;
  for (const slot of state.slots) {
    if (slot.cell) continue;
    const score = positions.length
      ? Math.min(...positions.map((position) => Math.abs(position - slot.position)))
      : -Math.abs(slot.position - center);
    if (score > bestScore) {
      bestScore = score;
      best = slot;
    }
  }
  return best;
}

function deployBoard(scenarioId, state) {
  let current = state;
  let guard = 0;
  while (guard < current.slots.length + 2) {
    guard += 1;
    const type = neededType(current);
    if (!type) break;
    const slot = bestEmptySlot(current);
    if (!slot) break;
    if (current.budget < current.cell_catalog[type].cost) break;
    current = command(["deploy", scenarioId, String(slot.slot), type]);
  }
  return current;
}

function reinforceForWave(scenarioId, state) {
  let current = state;
  const threat = threats(current);
  const order = Object.entries(threat)
    .sort((left, right) => right[1] - left[1])
    .map(([pathogen]) => COUNTER[pathogen]);
  for (const type of order) {
    const candidates = current.slots
      .filter((slot) => slot.cell?.type === type && slot.cell.level < 3)
      .sort((left, right) => left.cell.level - right.cell.level);
    for (const slot of candidates) {
      const reserve = current.slots.some((entry) => !entry.cell) ? 45 : 15;
      if (current.budget < reserve) return current;
      const next = tryCommand(["reinforce", scenarioId, String(slot.slot)]);
      if (!next) break;
      current = next;
    }
  }
  return current;
}

function sootheHot(scenarioId, state) {
  let current = state;
  const tolerance = current.inflammation_tolerance;
  for (let segment = 0; segment < current.inflammation.length; segment += 1) {
    const excess = current.inflammation[segment] - Math.floor(tolerance / 2);
    if (excess <= 0) continue;
    const affordable = Math.floor(Math.max(0, current.budget - 40) / current.soothe_cost_per_point);
    const amount = Math.min(excess, affordable);
    if (amount > 0) {
      current = command(["soothe", scenarioId, String(segment), String(amount)]);
    }
  }
  return current;
}

function defend(scenarioId) {
  command(["reset", scenarioId]);
  let state = command(["show", scenarioId]);
  while (state.status === "active") {
    state = sootheHot(scenarioId, state);
    state = deployBoard(scenarioId, state);
    state = reinforceForWave(scenarioId, state);
    state = command(["advance", scenarioId]);
  }
  if (state.end_reason !== "pathogen_cleared") {
    throw new Error(`${scenarioId} ended with ${state.end_reason}`);
  }
  return state;
}

for (const scenario of command(["scenarios"])) {
  const final = defend(scenario.scenario_id);
  console.log(
    `${final.scenario_id}: score=${final.score} target=${final.minimum_score} ` +
      `organ=${final.organ.integrity} leaks=${final.leaks}`,
  );
}
