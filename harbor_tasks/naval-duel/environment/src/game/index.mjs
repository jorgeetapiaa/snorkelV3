import { conflict } from "../http/errors.mjs";
import { shuffle } from "../util/rng.mjs";
import { makeShip, resolveTurn } from "./combat.mjs";
import { ROSTER_IDS } from "./data/roster.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic squadron and enemy gauntlet for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const squadronPool = shuffle(ROSTER_IDS, (Number(seed) + cfg.level * 7919) >>> 0);
  const squadron = squadronPool
    .slice(0, cfg.squadron_size)
    .map((id, slot) => makeShip(id, cfg.squadron_level, slot));

  const opponentPool = shuffle(ROSTER_IDS, (Number(seed) * 31 + cfg.level * 104729) >>> 0);
  const opponents = [];
  for (let i = 0; i < cfg.opponents; i += 1) {
    const id = opponentPool[i % opponentPool.length];
    const opponentLevel = cfg.opp_level_start + i * cfg.opp_level_step;
    opponents.push(makeShip(id, opponentLevel, -1));
  }
  return { cfg, squadron, opponents };
}

export class NavalDuelGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, squadron, opponents } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      squadron,
      opponents,
      active: 0,
      wave: 0,
      turn: 0,
      opponent: opponents[0],
      gage: null,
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
      throw conflict("a sunk flagship must be replaced before any other action");
    }
    if (action.type === "switch") {
      const target = this.run.squadron[action.index];
      if (!target) throw conflict("switch index out of range");
      if (target.sunk || target.hull <= 0) throw conflict("cannot switch to a sunk ship");
      if (action.index === this.run.active && this.run.pending !== "switch") {
        throw conflict("that ship already leads the line");
      }
    } else if (action.type === "fire") {
      const active = this.run.squadron[this.run.active];
      const battery = active.batteries[action.index];
      if (!battery) throw conflict("battery index out of range");
    }
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
