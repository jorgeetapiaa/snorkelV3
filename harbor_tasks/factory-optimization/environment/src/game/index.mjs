import { conflict } from "../http/errors.mjs";
import { levelConfig } from "./levels.mjs";
import { evaluatePlan } from "./scoring.mjs";
import { publicState } from "./stateView.mjs";

export class FactoryOptimizationGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    this.config = levelConfig(this.level, this.seed);
    this.score = 0;
    this.status = "ready";
    this.end_reason = null;
    this.plan_submitted = false;
    this.last_plan = null;
    this.economics = null;
  }

  submitPlan(plan) {
    if (this.plan_submitted) {
      throw conflict("plan already submitted for this factory run");
    }
    const economics = evaluatePlan(this.config, plan);
    this.plan_submitted = true;
    this.last_plan = plan;
    this.economics = economics;
    this.score = economics.net_24h;
    this.status = economics.status;
    this.end_reason = economics.end_reason;
    return this.publicState();
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
