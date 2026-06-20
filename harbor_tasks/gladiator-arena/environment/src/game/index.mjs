import { conflict } from "../http/errors.mjs";
import { shuffle } from "../util/rng.mjs";
import { makeFighter, resolveTurn } from "./combat.mjs";
import { ROSTER_IDS } from "./data/roster.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic troupe and opponent gauntlet for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const troupePool = shuffle(ROSTER_IDS, (Number(seed) + cfg.level * 7919) >>> 0);
  const troupe = troupePool
    .slice(0, cfg.troupe_size)
    .map((id, slot) => makeFighter(id, cfg.troupe_level, slot));

  const opponentPool = shuffle(ROSTER_IDS, (Number(seed) * 31 + cfg.level * 104729) >>> 0);
  const opponents = [];
  for (let i = 0; i < cfg.opponents; i += 1) {
    const id = opponentPool[i % opponentPool.length];
    const opponentLevel = cfg.opp_level_start + i * cfg.opp_level_step;
    opponents.push(makeFighter(id, opponentLevel, -1));
  }
  return { cfg, troupe, opponents };
}

export class GladiatorArenaGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, troupe, opponents } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      troupe,
      opponents,
      active: 0,
      wave: 0,
      turn: 0,
      opponent: opponents[0],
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
      throw conflict("a knocked-out gladiator must be replaced before any other action");
    }
    if (action.type === "switch") {
      const target = this.run.troupe[action.index];
      if (!target) throw conflict("switch index out of range");
      if (target.ko || target.hp <= 0) throw conflict("cannot switch to a knocked-out gladiator");
      if (action.index === this.run.active && this.run.pending !== "switch") {
        throw conflict("that gladiator is already in the arena");
      }
    } else if (action.type === "attack") {
      const active = this.run.troupe[this.run.active];
      const technique = active.techniques[action.index];
      if (!technique) throw conflict("technique index out of range");
    }
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
