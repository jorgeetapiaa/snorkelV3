import { conflict } from "../http/errors.mjs";
import { STARTER_DECK } from "./data/cards.mjs";
import { resolveTurn, startFight } from "./engine.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Resolve the level configuration for a run. Exposed so a planner can rebuild the
// same economy, enemy curve, and offer weighting locally from the seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  return { cfg, seed: Number(seed) };
}

// Create a fresh run with the opening deck and the first fight already started.
// Both the server and any local mirror build runs through this function so the
// deterministic outcome is identical for the same level, seed, and actions.
export function createRun(level, seed) {
  const cfg = levelConfig(level);
  const run = {
    seed: Number(seed),
    level: Number(level),
    cfg,
    deck: [...STARTER_DECK],
    fight: 0,
    fightsTotal: cfg.fights,
    phase: null,
    hp: cfg.start_hp,
    maxHp: cfg.start_hp,
    status: "active",
    end_reason: null,
    score: 0,
    wins: 0,
    energy: 0,
    block: 0,
    strength: 0,
    dexterity: 0,
    weak: 0,
    vulnerable: 0,
    poison: 0,
    powers: { strength_per_turn: 0, poison_per_turn: 0 },
    drawPile: [],
    discardPile: [],
    hand: [],
    reshuffleCount: 0,
    turn: 0,
    enemy: null,
    offers: null,
  };
  startFight(run, cfg);
  return run;
}

export class DeckGauntletGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    this.run = createRun(this.level, this.seed);
    this.config = this.run.cfg;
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
