import { conflict } from "../http/errors.mjs";
import { rollInt } from "../util/rng.mjs";
import { resolveTurn } from "./combat.mjs";
import { CREEPS, CREEP_IDS } from "./data/creeps.mjs";
import { levelConfig } from "./levels.mjs";
import { scaledHp } from "./stats.mjs";
import { publicState } from "./stateView.mjs";

const KIND_CREEP = 7;
// Boss archetypes cycle through the three armor types across boss waves (and
// within a multi-boss wave), so holding the line demands more than one damage type.
const BOSS_IDS = ["juggernaut", "leviathan", "harrier"];

// Build the fixed build slots for a level: evenly spaced positions along the lane.
function buildSlots(cfg) {
  const slots = [];
  for (let i = 0; i < cfg.slots; i += 1) {
    const position = Math.round(((i + 1) * cfg.path_length) / (cfg.slots + 1));
    slots.push({ position, tower: null });
  }
  return slots;
}

// Generate one wave's creep list deterministically. The wave gets larger and
// tougher over the run, draws from a widening pool of normal creep tiers, and on
// boss waves appends one or more bosses. Regular creeps are spread across the
// armor types available at the current tier (rotating light, heavy, shielded)
// so each wave mixes armor rather than favoring one damage type.
function buildWave(seed, waveIndex, cfg) {
  const knobs = cfg.wave_knobs;
  const count = Math.min(knobs.count_cap, knobs.base_count + waveIndex * knobs.count_growth);
  const hpMult = 1 + waveIndex * knobs.hp_growth;
  const tierCeil = Math.min(3, 1 + Math.floor(waveIndex / knobs.tier_step));
  const pool = CREEP_IDS.filter((id) => CREEPS[id].tier >= 1 && CREEPS[id].tier <= tierCeil && !BOSS_IDS.includes(id));
  const armorBuckets = ["light", "heavy", "shielded"]
    .map((armor) => pool.filter((id) => CREEPS[id].armor === armor))
    .filter((bucket) => bucket.length > 0);
  const creeps = [];
  for (let i = 0; i < count; i += 1) {
    const bucket = armorBuckets[i % armorBuckets.length];
    const id = bucket[rollInt(bucket.length, seed, waveIndex, i, KIND_CREEP)];
    creeps.push({ type: id, spawn_tick: i * cfg.spawn_interval, hp: scaledHp(CREEPS[id].hp, hpMult) });
  }
  const isBoss = (waveIndex + 1) % knobs.boss_every === 0;
  if (isBoss) {
    const bossWave = Math.floor((waveIndex + 1) / knobs.boss_every) - 1;
    for (let b = 0; b < knobs.boss_count; b += 1) {
      const bossId = BOSS_IDS[(bossWave + b) % BOSS_IDS.length];
      const spawnTick = (count + b) * cfg.spawn_interval;
      creeps.push({ type: bossId, spawn_tick: spawnTick, hp: scaledHp(CREEPS[bossId].hp, hpMult) });
    }
  }
  return { wave: waveIndex + 1, boss: isBoss, creeps };
}

// Build the deterministic lane, slots, and wave schedule for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const slots = buildSlots(cfg);
  const waves = [];
  for (let w = 0; w < cfg.waves; w += 1) waves.push(buildWave(numericSeed, w, cfg));
  return { cfg, slots, waves };
}

export class TowerDefenseGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, slots, waves } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      slots,
      waves,
      gold: cfg.start_gold,
      lives: cfg.start_lives,
      wave: 0,
      cleared: 0,
      kills_total: 0,
      leaks_total: 0,
      score: 0,
      status: "active",
      end_reason: null,
    };
  }

  get status() {
    return this.run.status;
  }

  get end_reason() {
    return this.run.end_reason;
  }

  get score() {
    return this.run.score;
  }

  act(action) {
    if (this.run.status === "complete") {
      throw conflict("the run is already complete");
    }
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
