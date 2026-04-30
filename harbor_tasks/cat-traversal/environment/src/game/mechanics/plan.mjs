import { applyArrivalBonuses } from "./arrival.mjs";
import { resolveCollisions } from "./collision.mjs";
import { applySpike, clearBuildingTile, consumeTile } from "./effects.mjs";
import { computeIntents, destinationKindOf, reverseDirection, tileAt } from "./movement.mjs";
import {
  COMMAND_COSTS,
  FLOOR_POWER,
  POWERPLANT_MULTIPLIER,
  TILE_TYPES,
} from "../world/tiles.mjs";

function destroyFloor(state, cat, building, floorIndex, events) {
  const command = building.commandsByFloor.get(floorIndex) ?? null;
  let basePower = FLOOR_POWER[building.type] ?? 0;
  let extraStomp = 0;
  if (command === "stomp") {
    extraStomp = basePower;
  }
  const beforePower = cat.power;
  cat.power += basePower + extraStomp;

  if (building.type === TILE_TYPES.POWERPLANT) {
    cat.power = Math.max(0, Math.floor(cat.power * POWERPLANT_MULTIPLIER));
  }

  if (command === "powerup") {
    cat.power = Math.max(0, Math.floor(cat.power * 2));
  }

  if (command && command.startsWith("turn_")) {
    cat.direction = command.slice("turn_".length);
  }

  building.floors_remaining -= 1;
  building.destroyed_floors.push({
    floor: floorIndex,
    by: cat.id,
    command,
    power_before: beforePower,
    power_after: cat.power,
  });
  events.push({
    kind: "floor_destroyed",
    cat_id: cat.id,
    building_id: building.building_id,
    floor: floorIndex,
    command,
    power_before: beforePower,
    power_after: cat.power,
  });

  if (building.floors_remaining <= 0) {
    clearBuildingTile(state, building.position[0], building.position[1]);
    building.fully_destroyed_turn = state.turn;
  }
}

function buildingAt(state, x, y) {
  const tile = tileAt(state, x, y);
  if (!tile.building_id) return null;
  return state.buildingMap.get(tile.building_id) ?? null;
}

function applyLanding(state, cat, events) {
  const [x, y] = cat.position;
  const tile = tileAt(state, x, y);
  if (tile.type === TILE_TYPES.BED && tile.color === cat.color) {
    cat.state = "arrived";
    cat.arrived = true;
    cat.arrival_turn = state.turn;
    state.arrivalOrder.push(cat.id);
    events.push({ kind: "arrival", cat_id: cat.id, turn: state.turn });
    return;
  }
  if (tile.type === TILE_TYPES.MUD) {
    consumeTile(state, x, y);
    cat.state = "stuck_mud";
    events.push({ kind: "mud", cat_id: cat.id, position: [x, y] });
    return;
  }
  if (tile.type === TILE_TYPES.SPIKE) {
    const change = applySpike(cat);
    consumeTile(state, x, y);
    cat.state = "active";
    events.push({ kind: "spike", cat_id: cat.id, position: [x, y], ...change });
    return;
  }
  const building = buildingAt(state, x, y);
  if (building) {
    const floorIndex = building.floors_remaining - 1;
    destroyFloor(state, cat, building, floorIndex, events);
    cat.state = building.floors_remaining > 0 ? "stomping" : "active";
    return;
  }
  cat.state = "active";
}

function applyIntents(state, cats, intents, events) {
  for (const cat of cats) {
    if (cat.state === "arrived" || cat.state === "dead") continue;
    const intent = intents.get(cat.id);
    if (!intent) continue;

    if (intent.kind === "blocked") {
      cat.direction = reverseDirection(cat.direction);
      cat.state = "active";
      events.push({ kind: "blocked", cat_id: cat.id, position: [...cat.position] });
      continue;
    }
    if (intent.kind === "wait_mud") {
      cat.state = "active";
      continue;
    }
    if (intent.kind === "stomp_floor") {
      const building = buildingAt(state, cat.position[0], cat.position[1]);
      if (!building || building.floors_remaining <= 0) {
        cat.state = "active";
        continue;
      }
      const floorIndex = building.floors_remaining - 1;
      destroyFloor(state, cat, building, floorIndex, events);
      cat.state = building.floors_remaining > 0 ? "stomping" : "active";
      continue;
    }
    if (intent.kind === "move") {
      const [tx, ty] = intent.targetPosition;
      const kind = destinationKindOf(state, tx, ty, cat.color);
      cat.position = [tx, ty];
      events.push({ kind: "move", cat_id: cat.id, to: [tx, ty], destination: kind });
      applyLanding(state, cat, events);
    }
  }
}

function allCatsFinished(cats) {
  return cats.every((cat) => cat.state === "arrived" || cat.state === "dead");
}

export function indexBuildings(state, plan) {
  state.buildingMap = new Map();
  for (const building of state.buildings) {
    const augmented = {
      ...building,
      floors_remaining: building.total_floors,
      commandsByFloor: new Map(),
      destroyed_floors: [],
      fully_destroyed_turn: null,
    };
    state.buildingMap.set(building.building_id, augmented);
  }
  for (const command of plan.commands) {
    const building = state.buildingMap.get(command.building_id);
    if (building) {
      building.commandsByFloor.set(command.floor, command.command);
    }
  }
}

export function applyPlan(state, plan) {
  for (const cat of state.cats) {
    cat.direction = plan.directions[cat.id];
    cat.state = "active";
    cat.power = 0;
    cat.position = [...cat.start];
    cat.arrived = false;
    cat.dead = false;
    cat.arrival_turn = null;
  }

  state.arrivalOrder = [];
  state.events = [];
  state.turn = 0;

  indexBuildings(state, plan);

  for (state.turn = 0; state.turn < state.horizon; state.turn += 1) {
    if (allCatsFinished(state.cats)) break;
    const intents = computeIntents(state, state.cats);
    const aliveCats = state.cats.filter((cat) => cat.state !== "arrived" && cat.state !== "dead");
    const deaths = resolveCollisions(intents, aliveCats);
    for (const death of deaths) {
      state.events.push({ kind: "death", ...death });
    }
    applyIntents(state, state.cats, intents, state.events);
  }

  const arrivalBonuses = applyArrivalBonuses(state.cats, state.arrivalOrder);
  state.arrivalBonuses = arrivalBonuses;

  state.status = "complete";
  state.end_reason = "horizon";
  state.plan_submitted = true;
  state.plan_meta = {
    total_cost: plan.totalCost,
    command_count: plan.commands.length,
  };

  state.totals = {
    buildings_destroyed: [...state.buildingMap.values()].filter((b) => b.floors_remaining <= 0).length,
    floors_destroyed: [...state.buildingMap.values()].reduce((acc, b) => acc + b.destroyed_floors.length, 0),
    powerplants_used: [...state.buildingMap.values()].filter((b) => b.type === TILE_TYPES.POWERPLANT && b.floors_remaining <= 0).length,
    arrivals: [...state.arrivalOrder],
    deaths: state.cats.filter((cat) => cat.state === "dead").map((cat) => cat.id),
  };

  return state;
}

export { COMMAND_COSTS };
