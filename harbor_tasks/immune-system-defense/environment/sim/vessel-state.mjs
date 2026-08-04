import { readFile, readdir } from "node:fs/promises";
import path from "node:path";

export const CELL_TYPES = {
  antibody: {
    name: "Antibody Swarm",
    cost: 40,
    damage: 8,
    range: 4,
    cooldown: 2,
    inflammation: 0,
    multipliers: { bacteria: 1.7, virus: 1.0, parasite: 0.5 },
  },
  phagocyte: {
    name: "Phagocyte",
    cost: 55,
    damage: 20,
    range: 2,
    cooldown: 4,
    inflammation: 0,
    multipliers: { bacteria: 1.0, virus: 0.5, parasite: 1.7 },
  },
  cytotoxic: {
    name: "Cytotoxic Cell",
    cost: 70,
    damage: 16,
    range: 3,
    cooldown: 3,
    inflammation: 1,
    multipliers: { bacteria: 0.5, virus: 1.7, parasite: 1.0 },
  },
};

export const PATHOGENS = {
  bacteria: { name: "Bacteria", hp: 28, speed: 0.5, organ_damage: 8, bounty: 5, split_interval: 9 },
  virus: { name: "Virus", hp: 40, speed: 0.6, organ_damage: 10, bounty: 8, disable: 5 },
  parasite: { name: "Parasite", hp: 65, speed: 0.4, organ_damage: 12, bounty: 12, drain: 1 },
};

const MAX_LEVEL = 3;
const SOOTHE_COST = 3;
const RECALL_FACTOR = 0.65;
const TICK_CAP = 1500;
const MAX_POPULATION = 80;
const INFLAMMATION_TOLERANCE = 12;
const MEMORY_CAP = 5;
const MEMORY_STEP = 0.08;
const PARASITE_EVASION = 0.5;

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function fail(message) {
  throw new Error(message);
}

export async function loadScenarios(directory) {
  const scenarios = {};
  for (const filename of (await readdir(directory)).filter((name) => name.endsWith(".json")).sort()) {
    const scenario = JSON.parse(await readFile(path.join(directory, filename), "utf8"));
    validateScenario(scenario);
    scenarios[scenario.scenario_id] = scenario;
  }
  return scenarios;
}

export function validateScenario(scenario) {
  if (!scenario || typeof scenario !== "object") fail("scenario must be an object");
  if (typeof scenario.scenario_id !== "string" || !scenario.scenario_id) fail("scenario_id is required");
  if (!Number.isInteger(scenario.vessel_length) || scenario.vessel_length < 4) fail("vessel_length must be at least 4");
  if (!Number.isInteger(scenario.organ_integrity) || scenario.organ_integrity <= 0) fail("organ_integrity must be positive");
  if (!Array.isArray(scenario.slot_positions) || scenario.slot_positions.length < 3) fail("slot_positions are required");
  if (!scenario.slot_positions.every((position) => Number.isInteger(position) && position >= 0 && position < scenario.vessel_length)) {
    fail("slot positions must name vessel segments");
  }
  if (!Number.isInteger(scenario.start_budget) || scenario.start_budget < 0) fail("start_budget must be non-negative");
  if (!Number.isInteger(scenario.between_wave_budget) || scenario.between_wave_budget < 0) fail("between_wave_budget must be non-negative");
  if (!Number.isInteger(scenario.minimum_score) || scenario.minimum_score < 0) fail("minimum_score must be non-negative");
  if (!Array.isArray(scenario.waves) || scenario.waves.length === 0) fail("waves are required");
  for (const wave of scenario.waves) {
    if (!Array.isArray(wave.groups) || wave.groups.length === 0) fail("each wave needs groups");
    for (const group of wave.groups) {
      if (!PATHOGENS[group.type]) fail(`unknown pathogen ${group.type}`);
      if (!Number.isInteger(group.count) || group.count <= 0) fail("group count must be positive");
      if (!Number.isInteger(group.interval) || group.interval <= 0) fail("group interval must be positive");
    }
  }
}

export function initialState(scenario) {
  return {
    scenario_id: scenario.scenario_id,
    status: "active",
    end_reason: null,
    budget: scenario.start_budget,
    wave: 0,
    waves_total: scenario.waves.length,
    vessel_length: scenario.vessel_length,
    organ: { integrity: scenario.organ_integrity, max_integrity: scenario.organ_integrity },
    inflammation: Array.from({ length: scenario.vessel_length }, () => 0),
    memory: { antibody: 0, phagocyte: 0, cytotoxic: 0 },
    slots: scenario.slot_positions.map((position, slot) => ({ slot, position, cell: null })),
    score: 0,
    cleared: 0,
    leaks: 0,
    last_report: null,
  };
}

function requireActive(state) {
  if (state.status !== "active") fail("scenario is already complete");
}

function requireInteger(value, name) {
  if (!Number.isInteger(value)) fail(`${name} must be an integer`);
  return value;
}

function counters(cellType, pathogenType) {
  return CELL_TYPES[cellType].multipliers[pathogenType] >= 1.5;
}

function cellStats(cell) {
  const base = CELL_TYPES[cell.type];
  const scale = 1 + (cell.level - 1) * 0.45;
  return {
    damage: Math.round(base.damage * scale),
    range: base.range + cell.level - 1,
    cooldown: base.cooldown,
    inflammation: base.inflammation,
    multipliers: base.multipliers,
  };
}

function reinforceCost(cell) {
  return Math.round(CELL_TYPES[cell.type].cost * (0.7 + 0.25 * cell.level));
}

function applyDeploy(state, move) {
  const slot = state.slots[requireInteger(move.slot, "slot")];
  if (!slot) fail("slot index out of range");
  if (slot.cell) fail("slot is occupied");
  const base = CELL_TYPES[move.cell];
  if (!base) fail("unknown cell type");
  if (state.budget < base.cost) fail("not enough budget");
  state.budget -= base.cost;
  slot.cell = { type: move.cell, level: 1, invested: base.cost };
}

function applyReinforce(state, move) {
  const slot = state.slots[requireInteger(move.slot, "slot")];
  if (!slot) fail("slot index out of range");
  if (!slot.cell) fail("slot is empty");
  if (slot.cell.level >= MAX_LEVEL) fail("cell is already at maximum level");
  const cost = reinforceCost(slot.cell);
  if (state.budget < cost) fail("not enough budget");
  state.budget -= cost;
  slot.cell.level += 1;
  slot.cell.invested += cost;
}

function applyRecall(state, move) {
  const slot = state.slots[requireInteger(move.slot, "slot")];
  if (!slot) fail("slot index out of range");
  if (!slot.cell) fail("slot is empty");
  state.budget += Math.floor(slot.cell.invested * RECALL_FACTOR);
  slot.cell = null;
}

function applySoothe(state, move) {
  const segment = requireInteger(move.segment, "segment");
  if (segment < 0 || segment >= state.inflammation.length) fail("segment out of range");
  const requested = requireInteger(move.amount, "amount");
  if (requested <= 0) fail("soothe amount must be positive");
  const amount = Math.min(requested, state.inflammation[segment]);
  if (amount <= 0) fail("segment has no inflammation");
  const cost = amount * SOOTHE_COST;
  if (state.budget < cost) fail("not enough budget");
  state.budget -= cost;
  state.inflammation[segment] -= amount;
}

function spawnWave(scenario, waveIndex) {
  const wave = scenario.waves[waveIndex];
  const hpScale = wave.hp_scale ?? 1;
  const units = [];
  let id = 0;
  for (const group of wave.groups) {
    const base = PATHOGENS[group.type];
    for (let count = 0; count < group.count; count += 1) {
      units.push({
        id,
        type: group.type,
        position: 0,
        hp: Math.round(base.hp * hpScale),
        spawn_tick: count * group.interval,
        spawned: false,
        alive: true,
        attached: false,
        split_clock: base.split_interval ?? 0,
      });
      id += 1;
    }
  }
  return { units, hpScale, nextId: id };
}

function chooseTarget(slot, stats, units) {
  const candidates = units.filter(
    (unit) => unit.spawned && unit.alive && Math.abs(slot.position - unit.position) <= stats.range,
  );
  candidates.sort((left, right) => right.position - left.position || left.id - right.id);
  return candidates[0] ?? null;
}

function damageUnit(unit, damage, cellType, report, memoryGain) {
  if (!unit.alive) return;
  unit.hp -= damage;
  if (unit.hp <= 0) {
    unit.alive = false;
    report.kills += 1;
    report.bounty += PATHOGENS[unit.type].bounty;
    if (counters(cellType, unit.type)) memoryGain[cellType] = true;
  }
}

function fireCell(state, slot, stats, target, report, memoryGain) {
  const cellType = slot.cell.type;
  const bonus = 1 + MEMORY_STEP * state.memory[cellType];
  let damage = Math.max(1, Math.round(stats.damage * stats.multipliers[target.type] * bonus));
  if (target.type === "parasite" && cellType !== "phagocyte") {
    damage = Math.max(1, Math.floor(damage * PARASITE_EVASION));
  }
  damageUnit(target, damage, cellType, report, memoryGain);
  if (stats.inflammation > 0) {
    state.inflammation[slot.position] += stats.inflammation;
    report.inflammation_added += stats.inflammation;
  }
}

export function resolveWave(scenario, state) {
  const spawn = spawnWave(scenario, state.wave);
  const units = spawn.units;
  const hpScale = spawn.hpScale;
  let nextId = spawn.nextId;
  const guns = state.slots.map((slot) =>
    slot.cell ? { stats: cellStats(slot.cell), cooldown: 0, disabled: 0 } : null,
  );
  const report = {
    wave: state.wave + 1,
    kills: 0,
    bounty: 0,
    organ_damage: 0,
    leaks: 0,
    inflammation_added: 0,
    ticks: 0,
  };
  const memoryGain = { antibody: false, phagocyte: false, cytotoxic: false };
  const pending = () => units.some((unit) => !unit.spawned || unit.alive);

  for (let tick = 0; tick < TICK_CAP && pending() && state.status === "active"; tick += 1) {
    for (const unit of units) {
      if (!unit.spawned && unit.spawn_tick <= tick) unit.spawned = true;
    }
    for (const gun of guns) {
      if (gun && gun.disabled > 0) gun.disabled -= 1;
    }
    for (const unit of units) {
      if (unit.type !== "virus" || !unit.spawned || !unit.alive || unit.attached) continue;
      let bestIndex = -1;
      let bestGap = Infinity;
      for (let index = 0; index < state.slots.length; index += 1) {
        const gun = guns[index];
        if (!gun || gun.disabled > 0) continue;
        const gap = Math.abs(state.slots[index].position - unit.position);
        if (gap <= 1 && gap < bestGap) {
          bestGap = gap;
          bestIndex = index;
        }
      }
      if (bestIndex >= 0) {
        guns[bestIndex].disabled = PATHOGENS.virus.disable;
        unit.attached = true;
      }
    }
    const originalCount = units.length;
    for (let index = 0; index < originalCount; index += 1) {
      const unit = units[index];
      if (unit.type !== "bacteria" || !unit.spawned || !unit.alive) continue;
      unit.split_clock -= 1;
      if (unit.split_clock <= 0) {
        unit.split_clock = PATHOGENS.bacteria.split_interval;
        if (units.length < MAX_POPULATION) {
          units.push({
            id: nextId,
            type: "bacteria",
            position: unit.position,
            hp: Math.round(PATHOGENS.bacteria.hp * hpScale),
            spawn_tick: tick,
            spawned: true,
            alive: true,
            attached: false,
            split_clock: PATHOGENS.bacteria.split_interval,
          });
          nextId += 1;
        }
      }
    }
    for (let index = 0; index < state.slots.length; index += 1) {
      const gun = guns[index];
      if (!gun || gun.disabled > 0) continue;
      if (gun.cooldown > 0) {
        gun.cooldown -= 1;
        continue;
      }
      const target = chooseTarget(state.slots[index], gun.stats, units);
      if (!target) continue;
      fireCell(state, state.slots[index], gun.stats, target, report, memoryGain);
      gun.cooldown = gun.stats.cooldown;
    }
    for (const unit of units) {
      if (!unit.spawned || !unit.alive) continue;
      const base = PATHOGENS[unit.type];
      if (base.drain) {
        state.organ.integrity -= base.drain;
        report.organ_damage += base.drain;
      }
      unit.position += base.speed;
      if (unit.position >= scenario.vessel_length) {
        unit.alive = false;
        state.organ.integrity -= base.organ_damage;
        report.organ_damage += base.organ_damage;
        report.leaks += 1;
      }
      if (state.organ.integrity <= 0) {
        state.organ.integrity = 0;
        state.status = "complete";
        state.end_reason = "organ_failure";
        break;
      }
    }
    report.ticks = tick + 1;
  }

  if (state.status === "active") {
    for (let segment = 0; segment < state.inflammation.length; segment += 1) {
      const over = Math.max(0, state.inflammation[segment] - INFLAMMATION_TOLERANCE);
      if (over > 0) {
        state.organ.integrity -= over;
        report.organ_damage += over;
      }
    }
    if (state.organ.integrity <= 0) {
      state.organ.integrity = 0;
      state.status = "complete";
      state.end_reason = "organ_failure";
    }
  }

  for (const type of ["antibody", "phagocyte", "cytotoxic"]) {
    if (memoryGain[type]) state.memory[type] = Math.min(MEMORY_CAP, state.memory[type] + 1);
  }

  state.cleared += report.kills;
  state.budget += report.bounty;
  state.score += 100 + report.kills * 3;
  state.leaks += report.leaks;
  state.wave += 1;
  if (state.status === "active" && state.wave >= scenario.waves.length) {
    state.status = "complete";
    state.end_reason = "pathogen_cleared";
    state.score +=
      state.organ.integrity * 2 +
      state.budget +
      (state.memory.antibody + state.memory.phagocyte + state.memory.cytotoxic) * 5;
  } else if (state.status === "active") {
    for (let segment = 0; segment < state.inflammation.length; segment += 1) {
      state.inflammation[segment] = Math.floor(state.inflammation[segment] / 2);
    }
    state.budget += scenario.between_wave_budget;
  }
  state.last_report = report;
  return report;
}

export function applyMove(scenario, state, move) {
  requireActive(state);
  if (!move || typeof move !== "object" || Array.isArray(move)) fail("move must be an object");
  switch (move.action) {
    case "deploy":
      applyDeploy(state, move);
      break;
    case "reinforce":
      applyReinforce(state, move);
      break;
    case "recall":
      applyRecall(state, move);
      break;
    case "soothe":
      applySoothe(state, move);
      break;
    case "advance":
      resolveWave(scenario, state);
      break;
    default:
      fail("unknown action");
  }
  return state;
}

export function replayMoves(scenario, moves) {
  const state = initialState(scenario);
  for (const move of moves) {
    if (move.scenario_id === scenario.scenario_id) applyMove(scenario, state, move);
  }
  return state;
}

export function publicView(scenario, state) {
  const nextWave = state.status === "active" ? clone(scenario.waves[state.wave]) : null;
  return {
    ...clone(state),
    minimum_score: scenario.minimum_score,
    between_wave_budget: scenario.between_wave_budget,
    inflammation_tolerance: INFLAMMATION_TOLERANCE,
    soothe_cost_per_point: SOOTHE_COST,
    memory_step: MEMORY_STEP,
    cell_catalog: clone(CELL_TYPES),
    pathogen_catalog: clone(PATHOGENS),
    next_wave: nextWave,
  };
}

export function completed(scenario, state) {
  return (
    state.status === "complete" &&
    state.end_reason === "pathogen_cleared" &&
    state.organ.integrity > 0 &&
    state.score >= scenario.minimum_score
  );
}
