import { HttpError } from "../http/errors.mjs";
import { ACTION_TYPES } from "./constants.mjs";
import { lineValueAtSale } from "./demand.mjs";
import { zoneOpenCapacity } from "./zones.mjs";
import { clamp } from "../util/math.mjs";

function ensureActionType(action) {
  if (!action || typeof action !== "object") {
    throw new HttpError(400, "invalid_action", "actions must be objects");
  }
  if (!ACTION_TYPES.has(action.type)) {
    throw new HttpError(400, "invalid_action_type", `unknown type: ${action.type}`);
  }
}

function requirePlant(state, plantId) {
  const plant = state.plantById.get(plantId);
  if (!plant) {
    throw new HttpError(400, "unknown_plant", plantId);
  }
  return plant;
}

function requireZone(state, zoneId) {
  const zone = state.zoneById.get(zoneId);
  if (!zone) {
    throw new HttpError(400, "unknown_zone", zoneId);
  }
  return zone;
}

function requireOrchid(state, orchidId) {
  const orchid = state.catalogById.get(orchidId);
  if (!orchid) {
    throw new HttpError(400, "unknown_orchid", orchidId);
  }
  return orchid;
}

function detachFromZone(state, plant) {
  if (!plant.zone_id) return;
  const zone = state.zoneById.get(plant.zone_id);
  zone.occupants = zone.occupants.filter((id) => id !== plant.plant_id);
}

export function applyActions(state, payload) {
  const actions = Array.isArray(payload?.actions) ? payload.actions : [];
  if (actions.length > state.levelSpec.maxActionsPerTurn) {
    throw new HttpError(400, "too_many_actions", `${actions.length} > ${state.levelSpec.maxActionsPerTurn}`);
  }

  const events = [];
  for (const action of actions) {
    ensureActionType(action);
    if (action.type === "WAIT") {
      events.push({ type: "wait" });
      continue;
    }
    if (action.type === "BUY") {
      const orchid = requireOrchid(state, action.orchid_id);
      if (state.ledger.cash < orchid.buy_cost) {
        throw new HttpError(400, "insufficient_cash", orchid.orchid_id);
      }
      const plant = {
        plant_id: state.nextPlantId(),
        orchid_id: orchid.orchid_id,
        family: orchid.family,
        profile: orchid.profile,
        size: orchid.size,
        zone_id: null,
        age: 0,
        progress: 0,
        stage: "staging",
        health: 72 + orchid.rough_hardiness * 4,
        stress: 18,
        bud_count: 0,
        bloom_days: 0,
        bloom_quality: 0,
        recent_growth: 0,
        recent_signal: { water: "ok", fertilizer: "ok", light: "ok", vigor: "waiting" },
      };
      state.plants.push(plant);
      state.plantById.set(plant.plant_id, plant);
      state.ledger.cash -= orchid.buy_cost;
      state.ledger.purchase_spend += orchid.buy_cost;
      events.push({ type: "buy", orchid_id: orchid.orchid_id, plant_id: plant.plant_id });
      continue;
    }
    if (action.type === "PLACE" || action.type === "MOVE") {
      const plant = requirePlant(state, action.plant_id);
      const zone = requireZone(state, action.zone_id);
      if (plant.zone_id === zone.zone_id && action.type === "MOVE") {
        events.push({ type: "noop_move", plant_id: plant.plant_id, zone_id: zone.zone_id });
        continue;
      }
      const available = zoneOpenCapacity(zone, state.plantById) + (plant.zone_id === zone.zone_id ? plant.size : 0);
      if (available < plant.size) {
        throw new HttpError(400, "zone_full", zone.zone_id);
      }
      detachFromZone(state, plant);
      if (action.type === "MOVE" && plant.zone_id) {
        state.ledger.cash -= state.levelSpec.moveCost;
        state.ledger.move_cost += state.levelSpec.moveCost;
      }
      plant.zone_id = zone.zone_id;
      if (!zone.occupants.includes(plant.plant_id)) {
        zone.occupants.push(plant.plant_id);
      }
      if (plant.stage === "staging") plant.stage = "growing";
      events.push({ type: action.type.toLowerCase(), plant_id: plant.plant_id, zone_id: zone.zone_id });
      continue;
    }
    if (action.type === "SET_CARE") {
      const zone = requireZone(state, action.zone_id);
      zone.care = {
        water: clamp(Number(action.water), 1, 5),
        fertilizer: clamp(Number(action.fertilizer), 1, 5),
        light: clamp(Number(action.light), 1, 5),
      };
      events.push({ type: "set_care", zone_id: zone.zone_id, care: zone.care });
      continue;
    }
    if (action.type === "SET_PRICE") {
      const orchid = requireOrchid(state, action.orchid_id);
      const price = clamp(
        Math.round(Number(action.price) / 5) * 5,
        orchid.price_bounds.min,
        orchid.price_bounds.max,
      );
      const prior = state.priceByOrchidId.get(orchid.orchid_id);
      if (prior !== price) {
        state.ledger.cash -= state.levelSpec.repricingCost;
        state.ledger.repricing_cost += state.levelSpec.repricingCost;
      }
      state.priceByOrchidId.set(orchid.orchid_id, price);
      events.push({ type: "set_price", orchid_id: orchid.orchid_id, price });
      continue;
    }
    if (action.type === "SELL") {
      const plant = requirePlant(state, action.plant_id);
      const orchid = requireOrchid(state, plant.orchid_id);
      if (plant.stage !== "blooming") {
        throw new HttpError(400, "not_blooming", plant.plant_id);
      }
      const quote = lineValueAtSale(state, orchid, plant);
      state.ledger.cash += quote.sale_value;
      state.ledger.sales_value += quote.sale_value;
      state.ledger.plants_sold += 1;
      state.recent_sales.push({
        turn: state.turn,
        plant_id: plant.plant_id,
        orchid_id: orchid.orchid_id,
        family: orchid.family,
        profile: orchid.profile,
        phase: quote.phase,
        price: quote.price,
        sale_value: quote.sale_value,
      });
      detachFromZone(state, plant);
      state.plants = state.plants.filter((entry) => entry.plant_id !== plant.plant_id);
      state.plantById.delete(plant.plant_id);
      events.push({
        type: "sell",
        plant_id: plant.plant_id,
        orchid_id: orchid.orchid_id,
        sale_value: quote.sale_value,
      });
      continue;
    }
  }

  state.last_turn = events;
}
