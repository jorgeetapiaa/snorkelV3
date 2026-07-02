import { conflict } from "../http/errors.mjs";
import { shuffle } from "../util/rng.mjs";
import { makeFencer, resolveTurn } from "./combat.mjs";
import { ROSTER_IDS } from "./data/roster.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic squad and opponent gauntlet for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const squadPool = shuffle(ROSTER_IDS, (Number(seed) + cfg.level * 7919) >>> 0);
  const squad = squadPool
    .slice(0, cfg.squad_size)
    .map((id, slot) => makeFencer(id, cfg.squad_level, slot));

  const opponentPool = shuffle(ROSTER_IDS, (Number(seed) * 31 + cfg.level * 104729) >>> 0);
  const opponents = [];
  for (let i = 0; i < cfg.opponents; i += 1) {
    const id = opponentPool[i % opponentPool.length];
    const opponentLevel = cfg.opp_level_start + i * cfg.opp_level_step;
    opponents.push(makeFencer(id, opponentLevel, -1));
  }
  return { cfg, squad, opponents };
}

export class DuelingBladesGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, squad, opponents } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      squad,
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
      throw conflict("a fallen fencer must be replaced before any other action");
    }
    if (action.type === "switch") {
      const target = this.run.squad[action.index];
      if (!target) throw conflict("switch index out of range");
      if (target.ko || target.hp <= 0) throw conflict("cannot switch to a fallen fencer");
      if (action.index === this.run.active && this.run.pending !== "switch") {
        throw conflict("that fencer is already on the piste");
      }
    } else if (action.type === "lunge") {
      const active = this.run.squad[this.run.active];
      const blade = active.blades[action.index];
      if (!blade) throw conflict("blade index out of range");
    }
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
