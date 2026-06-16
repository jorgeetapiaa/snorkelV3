import { conflict } from "../http/errors.mjs";
import { shuffle } from "../util/rng.mjs";
import { makeMon, resolveTurn } from "./battle.mjs";
import { SPECIES_IDS } from "./data/species.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic party and enemy gauntlet for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const partyPool = shuffle(SPECIES_IDS, (Number(seed) + cfg.level * 7919) >>> 0);
  const team = partyPool
    .slice(0, cfg.party_size)
    .map((speciesId, slot) => makeMon(speciesId, cfg.party_level, slot));

  const enemyPool = shuffle(SPECIES_IDS, (Number(seed) * 31 + cfg.level * 104729) >>> 0);
  const enemies = [];
  for (let i = 0; i < cfg.waves; i += 1) {
    const speciesId = enemyPool[i % enemyPool.length];
    const enemyLevel = cfg.enemy_level_start + i * cfg.enemy_level_step;
    enemies.push(makeMon(speciesId, enemyLevel, -1));
  }
  return { cfg, team, enemies };
}

export class MonsterRogueGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, team, enemies } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      team,
      enemies,
      active: 0,
      wave: 0,
      turn: 0,
      enemy: enemies[0],
      score: 0,
      defeated_count: 0,
      status: "active",
      end_reason: null,
      pending: null,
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
    this.validateAction(action);
    return resolveTurn(this.run, this.config, action);
  }

  validateAction(action) {
    if (this.run.pending === "switch" && action.type !== "switch") {
      throw conflict("a fainted party member must be replaced before any other action");
    }
    if (action.type === "switch") {
      const target = this.run.team[action.index];
      if (!target) throw conflict("switch index out of range");
      if (target.fainted || target.hp <= 0) throw conflict("cannot switch to a fainted party member");
      if (action.index === this.run.active && this.run.pending !== "switch") {
        throw conflict("that party member is already active");
      }
    } else if (action.type === "move") {
      const active = this.run.team[this.run.active];
      const slot = active.moves[action.index];
      if (!slot) throw conflict("move index out of range");
      if (slot.pp <= 0) throw conflict("that move has no PP remaining");
    }
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
