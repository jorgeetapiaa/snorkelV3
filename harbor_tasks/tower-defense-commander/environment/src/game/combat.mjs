import { conflict } from "../http/errors.mjs";
import { damageMultiplier } from "./data/damagetypes.mjs";
import { creepData } from "./data/creeps.mjs";
import { towerData } from "./data/towers.mjs";
import { buildCost, sellValue, towerStats, upgradeCost } from "./stats.mjs";

// ---------------------------------------------------------------------------
// Wave combat: a deterministic simulation of one wave walking the lane.
// ---------------------------------------------------------------------------

function makeCreep(entry, index) {
  const base = creepData(entry.type);
  return {
    type: entry.type,
    spawn_tick: entry.spawn_tick,
    index,
    hp: entry.hp,
    max_hp: entry.hp,
    pos: 0,
    speed: base.speed,
    armor: base.armor,
    bounty: base.bounty,
    leak: base.leak,
    slow_timer: 0,
    slow_factor: 1,
    spawned: false,
    alive: true,
    leaked: false,
  };
}

// Pick a tower's target: among creeps on the field within range of the slot, the
// one furthest along the lane, ties broken by spawn order. Returns null if none.
function pickTarget(creeps, slotPos, range) {
  let best = null;
  for (const creep of creeps) {
    if (!creep.spawned || !creep.alive) continue;
    if (Math.abs(creep.pos - slotPos) > range) continue;
    if (best === null || creep.pos > best.pos || (creep.pos === best.pos && creep.index < best.index)) {
      best = creep;
    }
  }
  return best;
}

// Resolve one wave against the current towers. slots is the array of build slots
// (each { position, tower }); creeps is the wave's spawn list (each { type,
// spawn_tick, hp }). Combat runs in ticks: each tick newly due creeps spawn,
// every ready tower fires at its furthest in-range target (with splash and slow
// applied on the hit), then creeps advance by their slowed speed and any that
// reach the end of the lane leak. Fully deterministic: no random values are
// consumed. Returns the wave outcome.
export function resolveWave(slots, creeps, cfg) {
  const field = creeps.map((entry, index) => makeCreep(entry, index));
  const guns = slots
    .map((slot) => (slot.tower ? { pos: slot.position, stats: towerStats(slot.tower.type, slot.tower.level), cooldown: 0 } : null))
    .filter(Boolean);

  let kills = 0;
  let leaks = 0;
  let livesLost = 0;
  let bounty = 0;
  let tick = 0;
  const pathLength = cfg.path_length;

  const pending = () => field.some((c) => !c.spawned) || field.some((c) => c.spawned && c.alive);
  while (tick < cfg.combat_tick_cap && pending()) {
    for (const creep of field) {
      if (!creep.spawned && creep.spawn_tick <= tick) creep.spawned = true;
    }
    for (const gun of guns) {
      if (gun.cooldown > 0) {
        gun.cooldown -= 1;
        continue;
      }
      const target = pickTarget(field, gun.pos, gun.stats.range);
      if (!target) continue;
      gun.cooldown = gun.stats.cooldown;
      const apply = (creep) => {
        const dmg = Math.max(1, Math.round(gun.stats.damage * damageMultiplier(gun.stats.damage_type, creep.armor)));
        creep.hp -= dmg;
        if (gun.stats.slow < 1) {
          creep.slow_timer = gun.stats.slow_ticks;
          creep.slow_factor = gun.stats.slow;
        }
        if (creep.hp <= 0 && creep.alive) {
          creep.alive = false;
          kills += 1;
          bounty += creep.bounty;
        }
      };
      apply(target);
      if (gun.stats.splash > 0) {
        for (const creep of field) {
          if (creep === target || !creep.spawned || !creep.alive) continue;
          if (Math.abs(creep.pos - target.pos) <= gun.stats.splash) apply(creep);
        }
      }
    }
    for (const creep of field) {
      if (!creep.spawned || !creep.alive) continue;
      const effSpeed = creep.slow_timer > 0 ? creep.speed * creep.slow_factor : creep.speed;
      if (creep.slow_timer > 0) creep.slow_timer -= 1;
      creep.pos += effSpeed;
      if (creep.pos >= pathLength) {
        creep.alive = false;
        creep.leaked = true;
        leaks += 1;
        livesLost += creep.leak;
      }
    }
    tick += 1;
  }

  return { kills, leaks, lives_lost: livesLost, bounty, ticks: tick };
}

// ---------------------------------------------------------------------------
// Economy and build helpers.
// ---------------------------------------------------------------------------

function interestOn(gold, cfg) {
  return Math.min(cfg.interest_cap, Math.floor(gold / cfg.interest_div));
}

function buildTower(run, cfg, action, report) {
  const slot = run.slots[action.slot];
  if (!slot) throw conflict("slot index out of range");
  if (slot.tower) throw conflict("that slot already holds a tower");
  towerData(action.tower);
  const cost = buildCost(action.tower);
  if (run.gold < cost) throw conflict("not enough gold to build that tower");
  run.gold -= cost;
  slot.tower = { type: action.tower, level: 1, invested: cost };
  report.events.push({ kind: "build", slot: action.slot, tower: action.tower, cost });
}

function upgradeTower(run, cfg, action, report) {
  const slot = run.slots[action.slot];
  if (!slot) throw conflict("slot index out of range");
  if (!slot.tower) throw conflict("that slot is empty");
  const max = towerData(slot.tower.type).max_level;
  if (slot.tower.level >= max) throw conflict("that tower is already at maximum level");
  const cost = upgradeCost(slot.tower.type, slot.tower.level);
  if (run.gold < cost) throw conflict("not enough gold to upgrade that tower");
  run.gold -= cost;
  slot.tower.level += 1;
  slot.tower.invested += cost;
  report.events.push({ kind: "upgrade", slot: action.slot, tower: slot.tower.type, level: slot.tower.level, cost });
}

function sellTower(run, cfg, action, report) {
  const slot = run.slots[action.slot];
  if (!slot) throw conflict("slot index out of range");
  if (!slot.tower) throw conflict("that slot is empty");
  const refund = sellValue(slot.tower.invested);
  run.gold += refund;
  report.events.push({ kind: "sell", slot: action.slot, tower: slot.tower.type, refund });
  slot.tower = null;
}

// End-of-run bonus for held lives and waves cleared.
export function finalBonus(run, cfg) {
  return Math.round(run.lives * cfg.scoring.life_bonus + run.cleared * cfg.scoring.wave_bonus);
}

function startWave(run, cfg, report) {
  const wave = run.waves[run.wave];
  const result = resolveWave(run.slots, wave.creeps, cfg);
  run.gold += result.bounty;
  run.lives = Math.max(0, run.lives - result.lives_lost);
  const earned = cfg.scoring.clear_points + (run.wave + 1) * cfg.scoring.wave_points + result.kills * cfg.scoring.kill_points;
  run.score += earned;
  run.kills_total += result.kills;
  run.leaks_total += result.leaks;
  report.events.push({
    kind: "wave",
    wave: run.wave + 1,
    kills: result.kills,
    leaks: result.leaks,
    lives_lost: result.lives_lost,
    bounty: result.bounty,
    earned,
    lives: run.lives,
  });

  run.wave += 1;
  if (run.lives <= 0) {
    run.cleared = run.wave - 1;
    run.status = "complete";
    run.end_reason = "overrun";
  } else {
    run.cleared = run.wave;
    if (run.wave >= run.waves.length) {
      run.status = "complete";
      run.end_reason = "held_the_line";
    } else {
      const income = cfg.base_income + interestOn(run.gold, cfg);
      run.gold += income;
      report.events.push({ kind: "wave_start", wave: run.wave + 1, gold: run.gold, income });
    }
  }

  if (run.status === "complete") {
    run.score += finalBonus(run, cfg);
  }
}

// Resolve one decision. action is one of:
//   { type: "build", slot, tower }  build a tower on an empty slot
//   { type: "upgrade", slot }       upgrade the tower on a slot
//   { type: "sell", slot }          sell the tower on a slot for a refund
//   { type: "start" }               send the next wave down the lane
// Mutates run, updates run.score, and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the run is already complete");
  const report = { wave: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;
  switch (action.type) {
    case "build":
      buildTower(run, cfg, action, report);
      break;
    case "upgrade":
      upgradeTower(run, cfg, action, report);
      break;
    case "sell":
      sellTower(run, cfg, action, report);
      break;
    case "start":
      startWave(run, cfg, report);
      break;
    default:
      throw conflict("unknown action type");
  }
  report.score_delta = run.score - startScore;
  return report;
}
