import { conflict } from "../http/errors.mjs";
import { shuffle } from "../util/rng.mjs";
import { makeDuelist, resolveTurn } from "./combat.mjs";
import { ROSTER_IDS } from "./data/roster.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic dojo and challenger gauntlet for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const dojoPool = shuffle(ROSTER_IDS, (Number(seed) + cfg.level * 7919) >>> 0);
  const dojo = dojoPool
    .slice(0, cfg.dojo_size)
    .map((id, slot) => makeDuelist(id, cfg.dojo_level, slot));

  const opponentPool = shuffle(ROSTER_IDS, (Number(seed) * 31 + cfg.level * 104729) >>> 0);
  const opponents = [];
  for (let i = 0; i < cfg.opponents; i += 1) {
    const id = opponentPool[i % opponentPool.length];
    const opponentLevel = cfg.opp_level_start + i * cfg.opp_level_step;
    opponents.push(makeDuelist(id, opponentLevel, -1));
  }
  return { cfg, dojo, opponents };
}

export class SamuraiDuelGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, dojo, opponents } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      dojo,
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
      throw conflict("a defeated duelist must be replaced before any other action");
    }
    if (action.type === "switch") {
      const target = this.run.dojo[action.index];
      if (!target) throw conflict("switch index out of range");
      if (target.ko || target.hp <= 0) throw conflict("cannot switch to a defeated duelist");
      if (action.index === this.run.active && this.run.pending !== "switch") {
        throw conflict("that duelist is already in the duel");
      }
    } else if (action.type === "strike") {
      const active = this.run.dojo[this.run.active];
      const form = active.forms[action.index];
      if (!form) throw conflict("form index out of range");
    } else if (action.type === "guard") {
      if (action.index < 0 || action.index > 2) throw conflict("guard stance index must be 0, 1, or 2");
    }
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
