import { spawnSync } from "node:child_process";

const SIEGE = process.env.SIEGE_BIN ?? "/app/bin/siege";

function command(args) {
  const result = spawnSync("node", [SIEGE, ...args], { encoding: "utf8" });
  if (result.status !== 0) {
    throw new Error(`siege ${args.join(" ")} failed: ${result.stderr || result.stdout}`);
  }
  return JSON.parse(result.stdout);
}

function counts(state) {
  const result = { archer: 0, oil: 0, ballista: 0 };
  for (const slot of state.slots) {
    if (slot.emplacement) result[slot.emplacement.type] += 1;
  }
  return result;
}

function nextThreats(state) {
  const result = { infantry: 0, cavalry: 0, siege: 0 };
  for (const group of state.next_wave?.groups ?? []) {
    result[group.type] += group.count;
  }
  return result;
}

function buildPriority(state) {
  const current = counts(state);
  const desired = {
    archer: Math.max(2, Math.ceil(state.slots.length * 0.4)),
    oil: Math.max(1, Math.floor(state.slots.length * 0.15)),
    ballista: Math.max(2, Math.ceil(state.slots.length * 0.4)),
  };
  const threats = nextThreats(state);
  const types = ["ballista", "archer", "oil"];
  if (threats.infantry > threats.siege + threats.cavalry) {
    types.splice(0, types.length, "archer", "oil", "ballista");
  } else if (threats.cavalry > threats.siege) {
    types.splice(0, types.length, "ballista", "oil", "archer");
  }
  return types.find((type) => current[type] < desired[type]) ?? types[0];
}

function bestEmptySlot(state, type) {
  const groups = state.next_wave?.groups ?? [];
  const baseRange = state.emplacement_catalog[type].range;
  let best = null;
  let bestScore = -Infinity;
  for (const slot of state.slots) {
    if (slot.emplacement) continue;
    let score = 0;
    for (const group of groups) {
      const lateral = Math.abs(slot.position - group.segment) * 2;
      const reach = baseRange - lateral;
      const match = state.emplacement_catalog[type].multipliers[group.type];
      score += group.count * match * Math.max(1, reach);
    }
    score -= Math.abs(slot.position - (state.walls.length - 1) / 2) * 0.1;
    if (score > bestScore) {
      bestScore = score;
      best = slot;
    }
  }
  return best;
}

function buildWhileUseful(campaignId, state) {
  let current = state;
  let guard = 0;
  while (guard < state.slots.length) {
    guard += 1;
    const type = buildPriority(current);
    const cost = current.emplacement_catalog[type].cost;
    if (current.supply < cost) break;
    const slot = bestEmptySlot(current, type);
    if (!slot) break;
    current = command(["build", campaignId, String(slot.slot), type]);
  }
  return current;
}

function repairThreatened(campaignId, state) {
  let current = state;
  const reserve = current.slots.some((slot) => !slot.emplacement) ? 90 : 45;
  for (const wall of [...current.walls].sort((left, right) => left.integrity - right.integrity)) {
    const missing = wall.max_integrity - wall.integrity;
    if (missing <= 0) continue;
    const affordable = Math.floor(Math.max(0, current.supply - reserve) / current.repair_cost_per_integrity);
    const amount = Math.min(missing, affordable, 40);
    if (amount > 0) {
      current = command(["repair", campaignId, String(wall.segment), String(amount)]);
    }
  }
  return current;
}

function upgradeForWave(campaignId, state) {
  let current = state;
  const threats = nextThreats(current);
  const priority =
    threats.siege > 0
      ? ["ballista", "archer", "oil"]
      : threats.infantry >= threats.cavalry
        ? ["archer", "oil", "ballista"]
        : ["ballista", "oil", "archer"];
  for (const type of priority) {
    const candidates = current.slots
      .filter((slot) => slot.emplacement?.type === type && slot.emplacement.level < 3)
      .sort((left, right) => left.emplacement.level - right.emplacement.level);
    for (const slot of candidates) {
      if (current.supply < 50) break;
      const before = current.supply;
      const attempt = spawnSync("node", [SIEGE, "upgrade", campaignId, String(slot.slot)], {
        encoding: "utf8",
      });
      if (attempt.status !== 0) break;
      current = JSON.parse(attempt.stdout);
      if (current.supply >= before) break;
    }
  }
  return current;
}

function defend(campaignId) {
  command(["reset", campaignId]);
  let state = command(["show", campaignId]);
  while (state.status === "active") {
    state = repairThreatened(campaignId, state);
    state = buildWhileUseful(campaignId, state);
    state = upgradeForWave(campaignId, state);
    state = command(["start", campaignId]);
  }
  if (state.end_reason !== "siege_lifted") {
    throw new Error(`${campaignId} ended with ${state.end_reason}`);
  }
  return state;
}

for (const campaign of command(["campaigns"])) {
  const final = defend(campaign.campaign_id);
  console.log(
    `${final.campaign_id}: score=${final.score} target=${final.minimum_score} ` +
      `walls=${final.walls.map((wall) => wall.integrity).join(",")}`,
  );
}
