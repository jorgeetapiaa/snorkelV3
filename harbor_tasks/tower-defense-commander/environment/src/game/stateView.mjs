import { CREEPS, creepData } from "./data/creeps.mjs";
import { TOWERS } from "./data/towers.mjs";
import { sellValue, towerStats, upgradeCost } from "./stats.mjs";

function towerView(slot, index) {
  const view = { index, position: slot.position, tower: null };
  if (slot.tower) {
    const stats = towerStats(slot.tower.type, slot.tower.level);
    const max = TOWERS[slot.tower.type].max_level;
    view.tower = {
      type: slot.tower.type,
      level: slot.tower.level,
      damage_type: stats.damage_type,
      damage: stats.damage,
      range: stats.range,
      cooldown: stats.cooldown,
      splash: stats.splash,
      slow: stats.slow,
      slow_ticks: stats.slow_ticks,
      upgrade_cost: slot.tower.level < max ? upgradeCost(slot.tower.type, slot.tower.level) : null,
      sell_value: sellValue(slot.tower.invested),
    };
  }
  return view;
}

function catalogView() {
  const catalog = {};
  for (const [id, entry] of Object.entries(TOWERS)) {
    catalog[id] = {
      cost: entry.cost,
      damage_type: entry.damage_type,
      max_level: entry.max_level,
      base: { ...entry.base },
    };
  }
  return catalog;
}

function waveView(wave) {
  const byType = new Map();
  for (const creep of wave.creeps) {
    const current = byType.get(creep.type) || { count: 0, hp: creep.hp };
    current.count += 1;
    current.hp = creep.hp;
    byType.set(creep.type, current);
  }
  const creeps = [];
  for (const [type, agg] of byType.entries()) {
    const base = creepData(type);
    creeps.push({
      type,
      count: agg.count,
      hp: agg.hp,
      armor: base.armor,
      speed: base.speed,
      bounty: base.bounty,
      leak: base.leak,
    });
  }
  return { wave: wave.wave, boss: wave.boss, total: wave.creeps.length, creeps };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const nextWave = run.wave < run.waves.length ? run.waves[run.wave] : null;
  return {
    level: game.level,
    seed: game.seed,
    map_name: cfg.name,
    waves_total: cfg.waves,
    wave: run.status === "complete" ? run.cleared : run.wave + 1,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    scoring: cfg.scoring,
    lives: run.lives,
    gold: run.gold,
    path_length: cfg.path_length,
    waves_cleared: run.cleared,
    kills_total: run.kills_total,
    leaks_total: run.leaks_total,
    base_income: cfg.base_income,
    interest_div: cfg.interest_div,
    interest_cap: cfg.interest_cap,
    slots: run.slots.map(towerView),
    tower_catalog: catalogView(),
    next_wave: nextWave ? waveView(nextWave) : null,
    waves_remaining: Math.max(0, run.waves.length - run.wave),
    creep_codex: Object.fromEntries(
      Object.entries(CREEPS).map(([id, c]) => [id, { armor: c.armor, speed: c.speed, bounty: c.bounty, leak: c.leak }]),
    ),
    server_info: serverInfo(),
  };
}
