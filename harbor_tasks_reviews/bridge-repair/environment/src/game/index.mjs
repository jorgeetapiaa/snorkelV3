import { normalizeActionPayload } from "./actions.mjs";
import { createBoats } from "./assets/boatFactory.mjs";
import { createBridges } from "./assets/bridgeFactory.mjs";
import { createCrews, createInspectors } from "./assets/crewFactory.mjs";
import { createMaterials } from "./assets/materials.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";
import { buildRiver } from "./world/buildRiver.mjs";
import { applyDecay } from "./mechanics/decay.mjs";
import { updateInspections } from "./mechanics/inspection.mjs";
import { loadCargo, unloadCargo } from "./mechanics/loading.mjs";
import { advanceTravel, sailBoat } from "./mechanics/movement.mjs";
import { updateRepairs } from "./mechanics/repair.mjs";
import { addReport } from "./mechanics/events.mjs";
import { computeScore, scoreTurn } from "./scoring.mjs";
import { Random, combineSeeds, hashString } from "../util/rng.mjs";

export class BridgeRepairGame {
  constructor(seed, level, serverInfo) {
    this.seed = seed;
    this.cfg = levelConfig(level);
    this.serverInfo = serverInfo;
    this.rng = new Random(combineSeeds(seed, hashString(`bridge-repair:${level}`)));
    this.world = buildRiver(this.cfg);
    this.bridges = createBridges(this.rng, this.cfg, this.world);
    this.boats = createBoats(this.cfg);
    this.inspectors = createInspectors(this.cfg);
    this.crews = createCrews(this.cfg);
    this.materials = createMaterials(this.cfg);
    this.cargoById = new Map(
      [...this.inspectors, ...this.crews, ...this.materials].map((cargo) => [cargo.id, cargo]),
    );
    this.turn = 0;
    this.scoreAccum = 0;
    this.status = "running";
    this.end_reason = null;
    this.recentReports = [];
    addReport(this, { event: "ready", bridge_count: this.bridges.length, boat_count: this.boats.length });
  }

  resolveActions(actions) {
    for (const boat of this.boats) {
      const action = actions.get(boat.id);
      if (!action || boat.destination) continue;
      if (action.type === "sail" && action.to) {
        sailBoat(this, boat, action.to);
      } else if (action.type === "load" && action.cargo_id) {
        loadCargo(this, boat, action.cargo_id);
      } else if (action.type === "unload" && action.cargo_id) {
        unloadCargo(this, boat, action.cargo_id);
      }
    }
  }

  act(payload) {
    if (this.status !== "running") {
      return this.publicState();
    }
    const actions = normalizeActionPayload(payload);
    advanceTravel(this);
    this.resolveActions(actions);
    updateInspections(this);
    updateRepairs(this);
    applyDecay(this);
    this.scoreAccum += scoreTurn(this);
    this.turn += 1;
    if (this.turn >= this.cfg.horizon) {
      this.status = "complete";
      this.end_reason = "horizon";
    }
    return this.publicState();
  }

  publicState() {
    const state = publicState(this, this.serverInfo);
    state.score = computeScore(this);
    return state;
  }
}
