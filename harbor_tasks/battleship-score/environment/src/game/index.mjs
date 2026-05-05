import { levelConfig } from "./levels.mjs";
import { applyPlan } from "./mechanics/plan.mjs";
import { publicState } from "./stateView.mjs";
import { buildBoard } from "./world/buildBoard.mjs";
import { shipCells } from "./world/ships.mjs";

export class BattleshipScoreGame {
  constructor(seed, level, serverInfo) {
    const cfg = levelConfig(level);
    const world = buildBoard(seed, cfg);

    this.seed = seed;
    this.level = cfg.level;
    this.serverInfo = serverInfo;
    this.width = world.width;
    this.height = world.height;
    this.heatmap = world.heatmap;
    this.peaks = world.peaks;
    this.baseSequence = world.baseSequence;
    this.fleet = world.fleet;
    this.horizon_shots = cfg.horizon_shots;
    this.hunt_followup_count = cfg.hunt_followup_count;

    this.shipStates = null;
    this.occupancy = null;
    this.alreadyShot = null;
    this.huntQueue = null;
    this.shotCursor = 0;
    this.shots_resolved = 0;
    this.events = [];
    this.score_breakdown = null;
    this.status = "ready";
    this.end_reason = null;
    this.plan_submitted = false;
    this.plan_meta = null;
  }

  submitPlan(plan) {
    if (this.plan_submitted) {
      const error = new Error("plan already submitted");
      error.status = 409;
      throw error;
    }
    const fleetMap = new Map(this.fleet.map((entry) => [entry.ship_id, entry]));
    const placements = (plan.placements ?? []).map((entry) => {
      const fleetEntry = fleetMap.get(entry.ship_id);
      const length = entry.length ?? (fleetEntry ? fleetEntry.length : 0);
      const placement = {
        ship_id: entry.ship_id,
        length,
        row: entry.row,
        col: entry.col,
        orientation: entry.orientation,
      };
      placement.cells = entry.cells ? entry.cells.map((c) => [...c]) : shipCells(placement);
      return placement;
    });
    applyPlan(this, { placements });
    return this.publicState();
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
