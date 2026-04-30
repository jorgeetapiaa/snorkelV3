import { combineSeeds, hashString } from "../util/rng.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";
import { buildCity } from "./world/buildCity.mjs";
import { applyPlan } from "./mechanics/plan.mjs";

export class CatTraversalGame {
  constructor(seed, level, serverInfo) {
    const cfg = levelConfig(level);
    const combined = combineSeeds(seed, hashString(`cat-traversal:${level}`));
    const world = buildCity(combined, cfg);

    this.seed = seed;
    this.level = cfg.level;
    this.serverInfo = serverInfo;
    this.width = world.width;
    this.height = world.height;
    this.tiles = world.tiles;
    this.beds = world.beds;
    this.buildings = world.buildings;
    this.obstacles = world.obstacles;
    this.budget = cfg.budget;
    this.horizon = cfg.horizon;

    this.cats = world.cats.map((cat) => ({
      id: cat.id,
      color: cat.color,
      priority: cat.priority,
      start: [...cat.start],
      direction: cat.direction,
      position: [...cat.start],
      power: 0,
      state: "active",
      arrived: false,
      dead: false,
      arrival_turn: null,
    }));

    this.turn = 0;
    this.status = "ready";
    this.end_reason = null;
    this.plan_submitted = false;
    this.plan_meta = null;
    this.arrivalOrder = [];
    this.events = [];
    this.arrivalBonuses = [];
  }

  submitPlan(plan) {
    if (this.plan_submitted) {
      const error = new Error("plan already submitted");
      error.status = 409;
      throw error;
    }
    const normalized = {
      directions: plan.directions ?? plan.initial_directions ?? {},
      commands: plan.commands ?? [],
      totalCost: plan.totalCost ?? 0,
    };
    applyPlan(this, normalized);
    return this.publicState();
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
