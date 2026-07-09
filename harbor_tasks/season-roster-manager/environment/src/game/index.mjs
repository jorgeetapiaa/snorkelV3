import { conflict } from "../http/errors.mjs";
import { buildRun, resolveTurn } from "./season.mjs";
import { publicState } from "./stateView.mjs";

export { buildRun, resolveTurn } from "./season.mjs";

export class SeasonRosterGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, opponents, waivers } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      opponents,
      level: cfg.start_lineup_cap,
      lineup_xp: 0,
      lineup_cap: cfg.start_lineup_cap,
      budget: cfg.start_budget,
      fan_support: cfg.start_fan_support,
      week: 0,
      roster: [],
      waivers,
      scoutCount: 0,
      streak: 0,
      score: 0,
      wins: 0,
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
      throw conflict("the season is already complete");
    }
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
