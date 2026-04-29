import { createIdFactory } from "../util/ids.mjs";
import { createRng } from "../util/rng.mjs";
import { generateCatalog } from "../catalog/generator.mjs";
import { getLevelSpec } from "./levels.mjs";
import { createZones } from "./zones.mjs";
import { applyActions } from "./actions.mjs";
import { advancePlant } from "./growth.mjs";
import { scoreForState } from "./scoring.mjs";
import { createPublicState } from "./publicState.mjs";

export class OrchidHouseGame {
  constructor(level) {
    this.levelSpec = getLevelSpec(level);
    this.current = null;
  }

  newGame(seed) {
    const rng = createRng(seed);
    const generated = generateCatalog(this.levelSpec, rng);
    const priceByOrchidId = new Map(generated.catalog.map((orchid) => [orchid.orchid_id, orchid.reference_price]));
    this.current = {
      seed,
      rng,
      levelSpec: this.levelSpec,
      turn: 0,
      status: "running",
      end_reason: null,
      catalog: generated.catalog,
      catalogById: new Map(generated.catalog.map((orchid) => [orchid.orchid_id, orchid])),
      zones: createZones(this.levelSpec),
      zoneById: null,
      plants: [],
      plantById: new Map(),
      nextPlantId: createIdFactory("plant"),
      priceByOrchidId,
      marketPlan: {
        phaseLength: this.levelSpec.phaseLength,
        phases: generated.marketPlan.phases,
      },
      recent_sales: [],
      last_turn: [],
      ledger: {
        cash: this.levelSpec.startingCash,
        sales_value: 0,
        plants_sold: 0,
        purchase_spend: 0,
        repricing_cost: 0,
        move_cost: 0,
      },
    };
    this.current.zoneById = new Map(this.current.zones.map((zone) => [zone.zone_id, zone]));
    return this.current;
  }

  requireActive() {
    if (!this.current) {
      throw new Error("no_active_game");
    }
    return this.current;
  }

  step(payload) {
    const state = this.requireActive();
    if (state.status !== "running") return state;
    applyActions(state, payload);
    const events = [...state.last_turn];
    for (const plant of [...state.plants]) {
      const orchid = state.catalogById.get(plant.orchid_id);
      const zone = plant.zone_id ? state.zoneById.get(plant.zone_id) : null;
      const result = advancePlant(plant, orchid, zone);
      if (result.removed) {
        const zoneState = plant.zone_id ? state.zoneById.get(plant.zone_id) : null;
        if (zoneState) {
          zoneState.occupants = zoneState.occupants.filter((id) => id !== plant.plant_id);
        }
        state.plants = state.plants.filter((entry) => entry.plant_id !== plant.plant_id);
        state.plantById.delete(plant.plant_id);
        if (result.event) events.push(result.event);
      }
    }
    state.last_turn = events.slice(-16);
    state.turn += 1;
    if (state.turn >= state.levelSpec.horizon) {
      state.status = "complete";
      state.end_reason = "horizon";
    }
    return state;
  }

  publicState(serverInfo = null) {
    const state = this.requireActive();
    return createPublicState(state, serverInfo);
  }

  finalScore() {
    return scoreForState(this.requireActive());
  }
}
