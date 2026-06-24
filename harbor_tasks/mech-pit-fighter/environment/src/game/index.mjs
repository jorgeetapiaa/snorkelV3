import { conflict } from "../http/errors.mjs";
import { shuffle } from "../util/rng.mjs";
import { makeMech, resolveTurn } from "./combat.mjs";
import { ROSTER_IDS } from "./data/roster.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic lance and enemy gauntlet for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const lancePool = shuffle(ROSTER_IDS, (Number(seed) + cfg.level * 7919) >>> 0);
  const lance = lancePool
    .slice(0, cfg.lance_size)
    .map((id, slot) => makeMech(id, cfg.lance_level, slot));

  const opponentPool = shuffle(ROSTER_IDS, (Number(seed) * 31 + cfg.level * 104729) >>> 0);
  const opponents = [];
  for (let i = 0; i < cfg.opponents; i += 1) {
    const id = opponentPool[i % opponentPool.length];
    const opponentLevel = cfg.opp_level_start + i * cfg.opp_level_step;
    opponents.push(makeMech(id, opponentLevel, -1));
  }
  return { cfg, lance, opponents };
}

export class MechPitGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, lance, opponents } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      lance,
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
      throw conflict("a wrecked mech must be replaced before any other action");
    }
    const active = this.run.lance[this.run.active];
    if (active && active.shutdown && action.type !== "vent" && action.type !== "switch" && this.run.pending !== "switch") {
      throw conflict("the active mech is shut down and must vent or switch out");
    }
    if (action.type === "switch") {
      const target = this.run.lance[action.index];
      if (!target) throw conflict("switch index out of range");
      if (target.destroyed || target.structure <= 0) throw conflict("cannot switch to a wrecked mech");
      if (action.index === this.run.active && this.run.pending !== "switch") {
        throw conflict("that mech is already in the pit");
      }
    } else if (action.type === "fire") {
      const weapon = this.run.lance[this.run.active].weapons[action.index];
      if (!weapon) throw conflict("weapon index out of range");
    }
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
