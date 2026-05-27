import { conflict } from "../http/errors.mjs";
import { levelConfig } from "./levels.mjs";
import { evaluateStrategy } from "./scoring.mjs";
import { publicState } from "./stateView.mjs";

export class WaterNetworkValvesGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    this.config = levelConfig(this.level, this.seed);
    this.score = 0;
    this.status = "ready";
    this.end_reason = null;
    this.plan_submitted = false;
    this.last_strategy = null;
    this.tournament = null;
  }

  submitPlan(plan) {
    if (this.plan_submitted) {
      throw conflict("strategy already submitted for this Water Network Valves run");
    }
    const tournament = evaluateStrategy(this.config, plan.strategy);
    this.plan_submitted = true;
    this.last_strategy = plan.strategy;
    this.tournament = tournament;
    this.score = tournament.score;
    this.status = tournament.status;
    this.end_reason = tournament.end_reason;
    return this.publicState();
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
