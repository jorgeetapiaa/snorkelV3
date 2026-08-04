import { readFile, readdir } from "node:fs/promises";
import path from "node:path";

export const MODULES = {
  autoloader: {
    name: "Autoloader",
    cost: 55,
    deltas: { cooldown: -1, damage: -3 },
  },
  lance: {
    name: "Lance Rounds",
    cost: 70,
    deltas: { pierce: 2, cooldown: 1 },
  },
  overcharge: {
    name: "Overcharge Coil",
    cost: 65,
    deltas: { damage: 8, pierce: -1 },
  },
  "twin-mount": {
    name: "Twin Mount",
    cost: 85,
    deltas: { burst: 1, damage: -4 },
  },
};

export const ENEMIES = {
  mite: { name: "Mite", hp: 6, speed: 0.9, core_damage: 4, bounty: 3 },
  husk: { name: "Husk", hp: 18, speed: 0.55, core_damage: 9, bounty: 6 },
  titan: { name: "Titan", hp: 60, speed: 0.32, core_damage: 20, bounty: 16 },
};

const MODULE_SLOTS = 5;
const PROGRAM_CAP = 40;
const SELL_FACTOR = 0.6;
const TICK_CAP = 4000;
const WAVE_BASE = 100;
const KILL_POINTS = 4;
const CORE_BONUS = 3;

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function fail(message) {
  throw new Error(message);
}

export async function loadArenas(directory) {
  const arenas = {};
  for (const filename of (await readdir(directory)).filter((name) => name.endsWith(".json")).sort()) {
    const arena = JSON.parse(await readFile(path.join(directory, filename), "utf8"));
    validateArena(arena);
    arenas[arena.arena_id] = arena;
  }
  return arenas;
}

export function validateArena(arena) {
  if (!arena || typeof arena !== "object") fail("arena must be an object");
  if (typeof arena.arena_id !== "string" || !arena.arena_id) fail("arena_id is required");
  if (!Number.isInteger(arena.sectors) || arena.sectors < 4) fail("sectors must be at least 4");
  if (!Number.isInteger(arena.radius) || arena.radius <= 0) fail("radius must be positive");
  if (!Number.isInteger(arena.core_hp) || arena.core_hp <= 0) fail("core_hp must be positive");
  const turret = arena.turret;
  if (!turret || typeof turret !== "object") fail("turret base is required");
  for (const field of ["damage", "cooldown", "pierce", "burst"]) {
    if (!Number.isInteger(turret[field]) || turret[field] < 1) fail(`turret.${field} must be a positive integer`);
  }
  if (!Number.isInteger(arena.start_salvage) || arena.start_salvage < 0) fail("start_salvage must be non-negative");
  if (!Number.isInteger(arena.between_wave_salvage) || arena.between_wave_salvage < 0) fail("between_wave_salvage must be non-negative");
  if (!Number.isInteger(arena.minimum_score) || arena.minimum_score < 0) fail("minimum_score must be non-negative");
  if (!Array.isArray(arena.waves) || arena.waves.length === 0) fail("waves are required");
  for (const wave of arena.waves) {
    if (!Array.isArray(wave.groups) || wave.groups.length === 0) fail("each wave needs groups");
    for (const group of wave.groups) {
      if (!ENEMIES[group.type]) fail(`unknown enemy ${group.type}`);
      if (!Number.isInteger(group.count) || group.count <= 0) fail("group count must be positive");
      if (!Number.isInteger(group.sector) || group.sector < 0 || group.sector >= arena.sectors) fail("group sector is invalid");
      if (!Number.isInteger(group.interval) || group.interval <= 0) fail("group interval must be positive");
    }
  }
}

export function initialState(arena) {
  return {
    arena_id: arena.arena_id,
    status: "active",
    end_reason: null,
    salvage: arena.start_salvage,
    wave: 0,
    waves_total: arena.waves.length,
    core_hp: arena.core_hp,
    core_max: arena.core_hp,
    modules: {},
    module_slots: MODULE_SLOTS,
    aim_program: null,
    score: 0,
    kills: 0,
    last_report: null,
  };
}

function requireActive(state) {
  if (state.status !== "active") fail("arena is already complete");
}

function requireInteger(value, name) {
  if (!Number.isInteger(value)) fail(`${name} must be an integer`);
  return value;
}

function slotsUsed(state) {
  return Object.values(state.modules).reduce((sum, entry) => sum + entry.count, 0);
}

export function effectiveTurret(arena, state) {
  const turret = {
    damage: arena.turret.damage,
    cooldown: arena.turret.cooldown,
    pierce: arena.turret.pierce,
    burst: arena.turret.burst,
  };
  for (const [type, entry] of Object.entries(state.modules)) {
    const deltas = MODULES[type].deltas;
    for (const [field, delta] of Object.entries(deltas)) {
      turret[field] += delta * entry.count;
    }
  }
  turret.damage = Math.max(1, turret.damage);
  turret.cooldown = Math.max(1, turret.cooldown);
  turret.pierce = Math.max(1, turret.pierce);
  turret.burst = Math.max(1, turret.burst);
  return turret;
}

function applyInstall(state, move) {
  const type = move.module;
  if (!MODULES[type]) fail("unknown module");
  if (slotsUsed(state) >= state.module_slots) fail("no free module slots");
  const cost = MODULES[type].cost;
  if (state.salvage < cost) fail("not enough salvage");
  state.salvage -= cost;
  const entry = state.modules[type] ?? { count: 0, invested: 0 };
  entry.count += 1;
  entry.invested += cost;
  state.modules[type] = entry;
}

function applyUninstall(state, move) {
  const type = move.module;
  if (!MODULES[type]) fail("unknown module");
  const entry = state.modules[type];
  if (!entry || entry.count <= 0) fail("module is not installed");
  const refund = Math.floor((entry.invested / entry.count) * SELL_FACTOR);
  entry.invested -= Math.floor(entry.invested / entry.count);
  entry.count -= 1;
  state.salvage += refund;
  if (entry.count <= 0) delete state.modules[type];
}

function applyAim(arena, state, move) {
  const program = move.program;
  if (!Array.isArray(program) || program.length === 0) fail("aim program must be a non-empty list");
  if (program.length > PROGRAM_CAP) fail("aim program is too long");
  for (const sector of program) {
    if (!Number.isInteger(sector) || sector < 0 || sector >= arena.sectors) fail("aim program names an invalid sector");
  }
  state.aim_program = program.slice();
}

function spawnWave(arena, waveIndex) {
  const wave = arena.waves[waveIndex];
  const enemies = [];
  let index = 0;
  for (const group of wave.groups) {
    for (let count = 0; count < group.count; count += 1) {
      const base = ENEMIES[group.type];
      const hpScale = wave.hp_scale ?? 1;
      enemies.push({
        id: index,
        type: group.type,
        sector: group.sector,
        spawn_tick: count * group.interval,
        hp: Math.round(base.hp * hpScale),
        radius: arena.radius,
        spawned: false,
        alive: true,
      });
      index += 1;
    }
  }
  return enemies;
}

function damageEnemy(enemy, damage, report) {
  if (!enemy.alive) return;
  enemy.hp -= damage;
  if (enemy.hp <= 0) {
    enemy.alive = false;
    report.kills += 1;
    report.bounty += ENEMIES[enemy.type].bounty;
  }
}

function fireVolley(turret, program, cursor, enemies, report) {
  let index = cursor;
  for (let shot = 0; shot < turret.burst; shot += 1) {
    const sector = program[index % program.length];
    index += 1;
    const line = enemies
      .filter((enemy) => enemy.spawned && enemy.alive && enemy.sector === sector)
      .sort((left, right) => left.radius - right.radius || left.id - right.id);
    for (let hit = 0; hit < turret.pierce && hit < line.length; hit += 1) {
      damageEnemy(line[hit], turret.damage, report);
    }
    report.shots += 1;
  }
  return index;
}

function advanceEnemies(arena, state, enemies, report) {
  for (const enemy of enemies) {
    if (!enemy.spawned || !enemy.alive) continue;
    enemy.radius -= ENEMIES[enemy.type].speed;
    if (enemy.radius <= 0) {
      enemy.alive = false;
      state.core_hp = Math.max(0, state.core_hp - ENEMIES[enemy.type].core_damage);
      report.leaks += 1;
      if (state.core_hp <= 0) {
        state.status = "complete";
        state.end_reason = "core_breached";
        return;
      }
    }
  }
}

export function resolveWave(arena, state) {
  const enemies = spawnWave(arena, state.wave);
  const turret = effectiveTurret(arena, state);
  const program = state.aim_program ?? Array.from({ length: arena.sectors }, (_, sector) => sector);
  const report = {
    wave: state.wave + 1,
    kills: 0,
    bounty: 0,
    leaks: 0,
    shots: 0,
    ticks: 0,
  };
  let cooldown = 0;
  let cursor = 0;
  const pending = () => enemies.some((enemy) => !enemy.spawned || enemy.alive);
  for (let tick = 0; tick < TICK_CAP && pending() && state.status === "active"; tick += 1) {
    for (const enemy of enemies) {
      if (!enemy.spawned && enemy.spawn_tick <= tick) enemy.spawned = true;
    }
    if (cooldown > 0) {
      cooldown -= 1;
    } else {
      cursor = fireVolley(turret, program, cursor, enemies, report);
      cooldown = turret.cooldown;
    }
    advanceEnemies(arena, state, enemies, report);
    report.ticks = tick + 1;
  }

  state.kills += report.kills;
  state.salvage += report.bounty;
  state.score += WAVE_BASE + report.kills * KILL_POINTS;
  state.wave += 1;
  if (state.status === "active" && state.wave >= arena.waves.length) {
    state.status = "complete";
    state.end_reason = "swarm_repelled";
    state.score += state.core_hp * CORE_BONUS + state.salvage;
  } else if (state.status === "active") {
    state.salvage += arena.between_wave_salvage;
  }
  state.last_report = report;
  return report;
}

export function applyMove(arena, state, move) {
  requireActive(state);
  if (!move || typeof move !== "object" || Array.isArray(move)) fail("move must be an object");
  switch (move.action) {
    case "install":
      applyInstall(state, move);
      break;
    case "uninstall":
      applyUninstall(state, move);
      break;
    case "aim":
      applyAim(arena, state, move);
      break;
    case "start":
      resolveWave(arena, state);
      break;
    default:
      fail("unknown action");
  }
  return state;
}

export function replayMoves(arena, moves) {
  const state = initialState(arena);
  for (const move of moves) {
    if (move.arena_id === arena.arena_id) applyMove(arena, state, move);
  }
  return state;
}

export function publicView(arena, state) {
  const nextWave = state.status === "active" ? clone(arena.waves[state.wave]) : null;
  return {
    ...clone(state),
    minimum_score: arena.minimum_score,
    sectors: arena.sectors,
    radius: arena.radius,
    between_wave_salvage: arena.between_wave_salvage,
    turret_base: clone(arena.turret),
    turret_effective: effectiveTurret(arena, state),
    module_catalog: clone(MODULES),
    enemy_catalog: clone(ENEMIES),
    next_wave: nextWave,
  };
}

export function completed(arena, state) {
  return (
    state.status === "complete" &&
    state.end_reason === "swarm_repelled" &&
    state.core_hp > 0 &&
    state.score >= arena.minimum_score
  );
}
