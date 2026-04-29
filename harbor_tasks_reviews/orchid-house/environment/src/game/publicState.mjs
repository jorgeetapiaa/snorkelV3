import { currentMarket, displaySummary } from "./demand.mjs";
import { effectiveZoneCare, zoneOpenCapacity, zoneUsage } from "./zones.mjs";
import { scoreForState } from "./scoring.mjs";

function publicCatalogLine(state, orchid) {
  return {
    orchid_id: orchid.orchid_id,
    family: orchid.family,
    profile: orchid.profile,
    prestige: orchid.prestige,
    size: orchid.size,
    rough_hardiness: orchid.rough_hardiness,
    tags: orchid.tags,
    buy_cost: orchid.buy_cost,
    reference_price: orchid.reference_price,
    price_bounds: orchid.price_bounds,
  };
}

export function createPublicState(state, serverInfo = null) {
  const display = displaySummary(state);
  return {
    level: state.levelSpec.level,
    turn: state.turn,
    score: scoreForState(state),
    status: state.status,
    end_reason: state.end_reason,
    catalog: state.catalog.map((orchid) => publicCatalogLine(state, orchid)),
    owned_plants: state.plants.map((plant) => ({
      plant_id: plant.plant_id,
      orchid_id: plant.orchid_id,
      family: plant.family,
      profile: plant.profile,
      zone_id: plant.zone_id,
      stage: plant.stage,
      size: plant.size,
      age: plant.age,
      health: plant.health,
      stress: plant.stress,
      bud_count: plant.bud_count,
      bloom_days: plant.bloom_days,
      recent_growth: plant.recent_growth,
      recent_signal: plant.recent_signal,
      active_price: state.priceByOrchidId.get(plant.orchid_id) || state.catalogById.get(plant.orchid_id).reference_price,
    })),
    zones: state.zones.map((zone) => ({
      zone_id: zone.zone_id,
      label: zone.label,
      climate_bias: zone.climate_bias,
      care: zone.care,
      effective_care: effectiveZoneCare(zone),
      capacity: zone.capacity,
      occupied_size: zoneUsage(zone, state.plantById),
      open_size: zoneOpenCapacity(zone, state.plantById),
      occupants: [...zone.occupants],
    })),
    prices: state.catalog.map((orchid) => ({
      orchid_id: orchid.orchid_id,
      current_price: state.priceByOrchidId.get(orchid.orchid_id) || orchid.reference_price,
      reference_price: orchid.reference_price,
      price_bounds: orchid.price_bounds,
    })),
    display_summary: display,
    recent_sales: state.recent_sales.slice(-12),
    ledger: { ...state.ledger },
    market: currentMarket(state),
    last_turn: state.last_turn,
    rules: {
      horizon: state.levelSpec.horizon,
      max_actions_per_turn: state.levelSpec.maxActionsPerTurn,
      repricing_cost: state.levelSpec.repricingCost,
      move_cost: state.levelSpec.moveCost,
      price_step: 5,
      score_definition: "total_sales_value",
    },
    server_info: serverInfo,
  };
}
