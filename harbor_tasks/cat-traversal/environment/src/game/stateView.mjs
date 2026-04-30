import { clone } from "../util/clone.mjs";
import { computeScore, ledgerSummary } from "./scoring.mjs";
import {
  COMMAND_COSTS,
  HORIZON,
  POWERPLANT_MULTIPLIER,
  SPIKE_MULTIPLIER,
  TILE_TYPES,
} from "./world/tiles.mjs";

function tileSnapshot(tile) {
  const out = { x: tile.x, y: tile.y, type: tile.type };
  if (tile.building_id) out.building_id = tile.building_id;
  if (typeof tile.floors_remaining === "number") out.floors_remaining = tile.floors_remaining;
  if (tile.color) out.color = tile.color;
  if (tile.cat_id) out.cat_id = tile.cat_id;
  return out;
}

function catSnapshot(cat) {
  return {
    id: cat.id,
    color: cat.color,
    priority: cat.priority,
    start: [...cat.start],
    position: [...cat.position],
    direction: cat.direction,
    power: cat.power,
    state: cat.state,
    arrived: !!cat.arrived,
    dead: !!cat.dead,
    arrival_turn: cat.arrival_turn ?? null,
  };
}

function buildingSnapshot(state, building) {
  const live = state.buildingMap?.get(building.building_id);
  return {
    building_id: building.building_id,
    type: building.type,
    position: [...building.position],
    total_floors: building.total_floors,
    floors_remaining: live ? live.floors_remaining : building.total_floors,
  };
}

export function publicState(state, serverInfo) {
  const tiles = state.tiles.map((row) => row.map(tileSnapshot));
  const cats = state.cats.map(catSnapshot);
  const buildings = state.buildings.map((b) => buildingSnapshot(state, b));

  return {
    level: state.level,
    seed: state.seed,
    turn: state.turn,
    score: computeScore(state),
    status: state.status,
    end_reason: state.end_reason,
    city: {
      width: state.width,
      height: state.height,
      tiles,
      buildings,
      beds: clone(state.beds),
      obstacles: clone(state.obstacles),
    },
    cats,
    budget: {
      starting: state.budget,
      spent: state.plan_meta?.total_cost ?? 0,
      remaining: state.budget - (state.plan_meta?.total_cost ?? 0),
    },
    command_costs: { ...COMMAND_COSTS },
    plan_submitted: !!state.plan_submitted,
    arrivals: [...(state.arrivalOrder ?? [])],
    arrival_bonuses: clone(state.arrivalBonuses ?? []),
    events: clone(state.events ?? []),
    ledger: state.plan_submitted ? ledgerSummary(state) : null,
    rules: {
      horizon: HORIZON,
      high_value_power: 500,
      low_value_power: 250,
      powerplant_multiplier: POWERPLANT_MULTIPLIER,
      powerup_multiplier: 2,
      stomp_doubles_floor: true,
      spike_multiplier: SPIKE_MULTIPLIER,
      arrival_bonus_first: 2000,
      arrival_multiplier_second: 3,
      arrival_multiplier_third: 5,
      tile_types: Object.values(TILE_TYPES),
    },
    server_info: serverInfo ? serverInfo() : null,
  };
}
