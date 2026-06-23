import { conflict } from "../http/errors.mjs";
import { levelConfig } from "./levels.mjs";
import { evaluatePlan } from "./scoring.mjs";
import { publicState } from "./stateView.mjs";

export class PowerDispatchGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    this.config = levelConfig(this.level, this.seed);
    this.score = 0;
    this.status = "ready";
    this.end_reason = null;
    this.plan_submitted = false;
    this.economics = null;
  }

  submitPlan(plan) {
    if (this.plan_submitted) {
      throw conflict("plan already submitted for this dispatch run");
    }
    const economics = evaluatePlan(this.config, plan);
    this.plan_submitted = true;
    this.economics = economics;
    this.score = economics.net_total;
    this.status = economics.status;
    this.end_reason = economics.end_reason;
    return this.publicState();
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
