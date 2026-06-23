import { conflict } from "../http/errors.mjs";
import { shuffle } from "../util/rng.mjs";
import { makeMage, resolveTurn } from "./combat.mjs";
import { ROSTER_IDS } from "./data/roster.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic coven and challenger gauntlet for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const covenPool = shuffle(ROSTER_IDS, (Number(seed) + cfg.level * 7919) >>> 0);
  const coven = covenPool
    .slice(0, cfg.coven_size)
    .map((id, slot) => makeMage(id, cfg.coven_level, slot));

  const opponentPool = shuffle(ROSTER_IDS, (Number(seed) * 31 + cfg.level * 104729) >>> 0);
  const opponents = [];
  for (let i = 0; i < cfg.opponents; i += 1) {
    const id = opponentPool[i % opponentPool.length];
    const opponentLevel = cfg.opp_level_start + i * cfg.opp_level_step;
    opponents.push(makeMage(id, opponentLevel, -1));
  }
  return { cfg, coven, opponents };
}

export class WizardDuelGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, coven, opponents } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      coven,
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
      throw conflict("a fallen mage must be replaced before any other action");
    }
    if (action.type === "switch") {
      const target = this.run.coven[action.index];
      if (!target) throw conflict("switch index out of range");
      if (target.dead || target.vitality <= 0) throw conflict("cannot switch to a fallen mage");
      if (action.index === this.run.active && this.run.pending !== "switch") {
        throw conflict("that mage is already leading the duel");
      }
    } else if (action.type === "cast") {
      const spell = this.run.coven[this.run.active].spells[action.index];
      if (!spell) throw conflict("spell index out of range");
      if (spell.kind !== "instant") throw conflict("that spell must be channeled, not cast");
    } else if (action.type === "channel") {
      const spell = this.run.coven[this.run.active].spells[action.index];
      if (!spell) throw conflict("spell index out of range");
      if (spell.kind !== "channel") throw conflict("that spell is instant and cannot be channeled");
    }
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
