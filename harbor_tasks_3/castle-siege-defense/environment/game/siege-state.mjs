import { readFile, readdir } from "node:fs/promises";
import path from "node:path";

export const EMPLACEMENTS = {
  archer: {
    name: "Archer Gallery",
    cost: 45,
    damage: 10,
    range: 10,
    cooldown: 2,
    multipliers: { infantry: 1.5, cavalry: 0.8, siege: 0.5 },
  },
  oil: {
    name: "Boiling Oil",
    cost: 65,
    damage: 35,
    range: 3,
    cooldown: 6,
    multipliers: { infantry: 1.4, cavalry: 1.25, siege: 0.6 },
  },
  ballista: {
    name: "Wall Ballista",
    cost: 80,
    damage: 32,
    range: 16,
    cooldown: 4,
    multipliers: { infantry: 0.7, cavalry: 1.25, siege: 1.8 },
  },
};

export const ATTACKERS = {
  infantry: { name: "Infantry", hp: 42, speed: 0.8, wall_damage: 8, attack_interval: 3, bounty: 7 },
  cavalry: { name: "Cavalry", hp: 68, speed: 1.3, wall_damage: 13, attack_interval: 3, bounty: 11 },
  siege: { name: "Siege Engine", hp: 145, speed: 0.35, wall_damage: 22, attack_interval: 6, bounty: 24, stand_off: 5 },
};

const MAX_LEVEL = 3;
const REPAIR_COST = 2;
const SELL_FACTOR = 0.65;
const TICK_CAP = 1200;

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function fail(message) {
  throw new Error(message);
}

export async function loadCampaigns(directory) {
  const campaigns = {};
  for (const filename of (await readdir(directory)).filter((name) => name.endsWith(".json")).sort()) {
    const campaign = JSON.parse(await readFile(path.join(directory, filename), "utf8"));
    validateCampaign(campaign);
    campaigns[campaign.campaign_id] = campaign;
  }
  return campaigns;
}

export function validateCampaign(campaign) {
  if (!campaign || typeof campaign !== "object") fail("campaign must be an object");
  if (typeof campaign.campaign_id !== "string" || !campaign.campaign_id) fail("campaign_id is required");
  if (!Number.isInteger(campaign.wall_segments) || campaign.wall_segments < 3) fail("wall_segments must be at least 3");
  if (!Number.isInteger(campaign.wall_integrity) || campaign.wall_integrity <= 0) fail("wall_integrity must be positive");
  if (!Array.isArray(campaign.slot_positions) || campaign.slot_positions.length < 3) fail("slot_positions are required");
  if (!campaign.slot_positions.every((position) => Number.isInteger(position) && position >= 0 && position < campaign.wall_segments)) {
    fail("slot positions must name wall segments");
  }
  if (!Number.isInteger(campaign.start_supply) || campaign.start_supply < 0) fail("start_supply must be non-negative");
  if (!Number.isInteger(campaign.between_wave_supply) || campaign.between_wave_supply < 0) fail("between_wave_supply must be non-negative");
  if (!Number.isInteger(campaign.minimum_score) || campaign.minimum_score < 0) fail("minimum_score must be non-negative");
  if (!Array.isArray(campaign.waves) || campaign.waves.length === 0) fail("waves are required");
  for (const wave of campaign.waves) {
    if (!Array.isArray(wave.groups) || wave.groups.length === 0) fail("each wave needs groups");
    for (const group of wave.groups) {
      if (!ATTACKERS[group.type]) fail(`unknown attacker ${group.type}`);
      if (!Number.isInteger(group.count) || group.count <= 0) fail("group count must be positive");
      if (!Number.isInteger(group.segment) || group.segment < 0 || group.segment >= campaign.wall_segments) fail("group segment is invalid");
      if (!Number.isInteger(group.interval) || group.interval <= 0) fail("group interval must be positive");
    }
  }
}

export function initialState(campaign) {
  return {
    campaign_id: campaign.campaign_id,
    status: "active",
    end_reason: null,
    supply: campaign.start_supply,
    wave: 0,
    waves_total: campaign.waves.length,
    walls: Array.from({ length: campaign.wall_segments }, (_, segment) => ({
      segment,
      integrity: campaign.wall_integrity,
      max_integrity: campaign.wall_integrity,
    })),
    slots: campaign.slot_positions.map((position, slot) => ({
      slot,
      position,
      emplacement: null,
    })),
    score: 0,
    kills: 0,
    last_report: null,
  };
}

function requireActive(state) {
  if (state.status !== "active") fail("campaign is already complete");
}

function requireInteger(value, name) {
  if (!Number.isInteger(value)) fail(`${name} must be an integer`);
  return value;
}

function emplacementStats(emplacement) {
  const base = EMPLACEMENTS[emplacement.type];
  const scale = 1 + (emplacement.level - 1) * 0.45;
  return {
    damage: Math.round(base.damage * scale),
    range: base.range + emplacement.level - 1,
    cooldown: base.cooldown,
    multipliers: base.multipliers,
  };
}

function upgradeCost(emplacement) {
  return Math.round(EMPLACEMENTS[emplacement.type].cost * (0.7 + 0.25 * emplacement.level));
}

function applyBuild(campaign, state, move) {
  const slot = state.slots[requireInteger(move.slot, "slot")];
  if (!slot) fail("slot index out of range");
  if (slot.emplacement) fail("slot is occupied");
  const base = EMPLACEMENTS[move.emplacement];
  if (!base) fail("unknown emplacement");
  if (state.supply < base.cost) fail("not enough supply");
  state.supply -= base.cost;
  slot.emplacement = { type: move.emplacement, level: 1, invested: base.cost };
}

function applyUpgrade(state, move) {
  const slot = state.slots[requireInteger(move.slot, "slot")];
  if (!slot) fail("slot index out of range");
  if (!slot.emplacement) fail("slot is empty");
  if (slot.emplacement.level >= MAX_LEVEL) fail("emplacement is already at maximum level");
  const cost = upgradeCost(slot.emplacement);
  if (state.supply < cost) fail("not enough supply");
  state.supply -= cost;
  slot.emplacement.level += 1;
  slot.emplacement.invested += cost;
}

function applySell(state, move) {
  const slot = state.slots[requireInteger(move.slot, "slot")];
  if (!slot) fail("slot index out of range");
  if (!slot.emplacement) fail("slot is empty");
  state.supply += Math.floor(slot.emplacement.invested * SELL_FACTOR);
  slot.emplacement = null;
}

function applyRepair(state, move) {
  const wall = state.walls[requireInteger(move.segment, "segment")];
  if (!wall) fail("wall segment out of range");
  const requested = requireInteger(move.amount, "amount");
  if (requested <= 0) fail("repair amount must be positive");
  const amount = Math.min(requested, wall.max_integrity - wall.integrity);
  if (amount <= 0) fail("wall segment is already at full integrity");
  const cost = amount * REPAIR_COST;
  if (state.supply < cost) fail("not enough supply");
  state.supply -= cost;
  wall.integrity += amount;
}

function spawnWave(campaign, waveIndex) {
  const wave = campaign.waves[waveIndex];
  const units = [];
  let index = 0;
  for (const group of wave.groups) {
    for (let count = 0; count < group.count; count += 1) {
      const base = ATTACKERS[group.type];
      const hpScale = wave.hp_scale ?? 1;
      units.push({
        id: index,
        type: group.type,
        segment: group.segment,
        spawn_tick: count * group.interval,
        hp: Math.round(base.hp * hpScale),
        distance: campaign.approach_distance,
        attack_clock: 0,
        spawned: false,
        alive: true,
      });
      index += 1;
    }
  }
  return units;
}

function targetDistance(slot, unit) {
  return unit.distance + Math.abs(slot.position - unit.segment) * 2;
}

function chooseTarget(slot, stats, units) {
  const candidates = units.filter(
    (unit) => unit.spawned && unit.alive && targetDistance(slot, unit) <= stats.range,
  );
  candidates.sort(
    (left, right) =>
      left.distance - right.distance ||
      (right.type === "siege" ? 1 : 0) - (left.type === "siege" ? 1 : 0) ||
      left.id - right.id,
  );
  return candidates[0] ?? null;
}

function damageUnit(unit, damage, report) {
  if (!unit.alive) return;
  unit.hp -= damage;
  if (unit.hp <= 0) {
    unit.alive = false;
    report.kills += 1;
    report.bounty += ATTACKERS[unit.type].bounty;
  }
}

function fireEmplacement(slot, gun, target, units, report) {
  const stats = gun.stats;
  const multiplier = stats.multipliers[target.type];
  const damage = Math.max(1, Math.round(stats.damage * multiplier));
  if (slot.emplacement.type === "oil") {
    for (const unit of units) {
      if (!unit.spawned || !unit.alive) continue;
      if (Math.abs(unit.segment - target.segment) > 1) continue;
      if (Math.abs(unit.distance - target.distance) > 1.5) continue;
      damageUnit(unit, Math.max(1, Math.round(stats.damage * stats.multipliers[unit.type])), report);
    }
  } else {
    damageUnit(target, damage, report);
  }
}

function attackWalls(campaign, state, units, report) {
  for (const unit of units) {
    if (!unit.spawned || !unit.alive) continue;
    const base = ATTACKERS[unit.type];
    const stop = base.stand_off ?? 0;
    if (unit.distance > stop) {
      unit.distance = Math.max(stop, unit.distance - base.speed);
      continue;
    }
    if (unit.attack_clock > 0) {
      unit.attack_clock -= 1;
      continue;
    }
    unit.attack_clock = base.attack_interval;
    const wall = state.walls[unit.segment];
    wall.integrity = Math.max(0, wall.integrity - base.wall_damage);
    report.wall_damage += base.wall_damage;
    if (wall.integrity <= 0) {
      state.status = "complete";
      state.end_reason = "wall_breached";
      return;
    }
  }
}

export function resolveWave(campaign, state) {
  const units = spawnWave(campaign, state.wave);
  const guns = state.slots.map((slot) =>
    slot.emplacement
      ? { stats: emplacementStats(slot.emplacement), cooldown: 0 }
      : null,
  );
  const report = {
    wave: state.wave + 1,
    kills: 0,
    bounty: 0,
    wall_damage: 0,
    ticks: 0,
  };
  const pending = () => units.some((unit) => !unit.spawned || unit.alive);
  for (let tick = 0; tick < TICK_CAP && pending() && state.status === "active"; tick += 1) {
    for (const unit of units) {
      if (!unit.spawned && unit.spawn_tick <= tick) unit.spawned = true;
    }
    for (let index = 0; index < state.slots.length; index += 1) {
      const gun = guns[index];
      if (!gun) continue;
      if (gun.cooldown > 0) {
        gun.cooldown -= 1;
        continue;
      }
      const target = chooseTarget(state.slots[index], gun.stats, units);
      if (!target) continue;
      fireEmplacement(state.slots[index], gun, target, units, report);
      gun.cooldown = gun.stats.cooldown;
    }
    attackWalls(campaign, state, units, report);
    report.ticks = tick + 1;
  }

  state.kills += report.kills;
  state.supply += report.bounty;
  state.score += 100 + report.kills * 4;
  state.wave += 1;
  if (state.status === "active" && state.wave >= campaign.waves.length) {
    state.status = "complete";
    state.end_reason = "siege_lifted";
    state.score +=
      state.walls.reduce((sum, wall) => sum + wall.integrity, 0) * 2 +
      state.supply;
  } else if (state.status === "active") {
    state.supply += campaign.between_wave_supply;
  }
  state.last_report = report;
  return report;
}

export function applyMove(campaign, state, move) {
  requireActive(state);
  if (!move || typeof move !== "object" || Array.isArray(move)) fail("move must be an object");
  switch (move.action) {
    case "build":
      applyBuild(campaign, state, move);
      break;
    case "upgrade":
      applyUpgrade(state, move);
      break;
    case "sell":
      applySell(state, move);
      break;
    case "repair":
      applyRepair(state, move);
      break;
    case "start":
      resolveWave(campaign, state);
      break;
    default:
      fail("unknown action");
  }
  return state;
}

export function replayMoves(campaign, moves) {
  const state = initialState(campaign);
  for (const move of moves) {
    if (move.campaign_id === campaign.campaign_id) applyMove(campaign, state, move);
  }
  return state;
}

export function publicView(campaign, state) {
  const nextWave =
    state.status === "active"
      ? clone(campaign.waves[state.wave])
      : null;
  return {
    ...clone(state),
    minimum_score: campaign.minimum_score,
    approach_distance: campaign.approach_distance,
    between_wave_supply: campaign.between_wave_supply,
    repair_cost_per_integrity: REPAIR_COST,
    emplacement_catalog: clone(EMPLACEMENTS),
    attacker_catalog: clone(ATTACKERS),
    next_wave: nextWave,
  };
}

export function completed(campaign, state) {
  return (
    state.status === "complete" &&
    state.end_reason === "siege_lifted" &&
    state.walls.every((wall) => wall.integrity > 0) &&
    state.score >= campaign.minimum_score
  );
}
