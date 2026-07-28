function closedObject(value, keys, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`${label} must be an object`);
  }
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} has invalid keys`);
  }
  return value;
}

function integer(value, minimum, label) {
  if (!Number.isInteger(value) || value < minimum) {
    throw new Error(`${label} must be an integer of at least ${minimum}`);
  }
  return value;
}

export function validateIncident(raw) {
  const incident = closedObject(
    raw,
    [
      "incident_id",
      "turns",
      "required_holds",
      "minimum_score",
      "spread_threshold",
      "resources",
      "cells",
      "events",
    ],
    "incident",
  );
  if (typeof incident.incident_id !== "string" || !incident.incident_id) {
    throw new Error("incident_id must be a nonempty string");
  }
  integer(incident.turns, 1, "turns");
  integer(incident.required_holds, 1, "required_holds");
  integer(incident.minimum_score, 0, "minimum_score");
  integer(incident.spread_threshold, 1, "spread_threshold");

  const resources = closedObject(
    incident.resources,
    [
      "water",
      "water_capacity",
      "reserve_water",
      "heat",
      "heat_limit",
      "line_charges",
      "line_capacity",
    ],
    "resources",
  );
  for (const key of Object.keys(resources)) integer(resources[key], 0, `resources.${key}`);
  if (
    resources.water > resources.water_capacity ||
    resources.heat > resources.heat_limit ||
    resources.line_charges > resources.line_capacity
  ) {
    throw new Error("initial resources exceed their capacities");
  }

  if (!Array.isArray(incident.cells) || incident.cells.length < 4) {
    throw new Error("cells must contain at least four ridges");
  }
  const cellIds = new Set();
  let structures = 0;
  for (const [index, rawCell] of incident.cells.entries()) {
    const cell = closedObject(
      rawCell,
      ["id", "fuel", "structure", "neighbors"],
      `cells[${index}]`,
    );
    if (typeof cell.id !== "string" || !cell.id || cellIds.has(cell.id)) {
      throw new Error(`cells[${index}].id is invalid`);
    }
    cellIds.add(cell.id);
    integer(cell.fuel, 1, `${cell.id}.fuel`);
    integer(cell.structure, 0, `${cell.id}.structure`);
    if (cell.structure > 0) structures += 1;
    if (!Array.isArray(cell.neighbors) || cell.neighbors.length === 0) {
      throw new Error(`${cell.id}.neighbors must be a nonempty array`);
    }
  }
  for (const cell of incident.cells) {
    for (const neighbor of cell.neighbors) {
      if (!cellIds.has(neighbor) || neighbor === cell.id) {
        throw new Error(`${cell.id} has an invalid neighbor`);
      }
    }
  }
  if (incident.required_holds > structures) {
    throw new Error("required_holds exceeds structure count");
  }

  if (!Array.isArray(incident.events) || incident.events.length !== incident.turns) {
    throw new Error("events must contain exactly turns entries");
  }
  for (const [turn, rawEvent] of incident.events.entries()) {
    const event = closedObject(rawEvent, ["weather", "ignitions"], `events[${turn}]`);
    const weather = closedObject(
      event.weather,
      ["wind_to", "wind_force", "dryness"],
      `events[${turn}].weather`,
    );
    if (weather.wind_to !== null && !cellIds.has(weather.wind_to)) {
      throw new Error(`events[${turn}].weather.wind_to is unknown`);
    }
    integer(weather.wind_force, 0, `events[${turn}].weather.wind_force`);
    integer(weather.dryness, 0, `events[${turn}].weather.dryness`);
    if (!Array.isArray(event.ignitions)) {
      throw new Error(`events[${turn}].ignitions must be an array`);
    }
    for (const [index, rawIgnition] of event.ignitions.entries()) {
      const ignition = closedObject(
        rawIgnition,
        ["cell", "intensity"],
        `events[${turn}].ignitions[${index}]`,
      );
      if (!cellIds.has(ignition.cell)) {
        throw new Error(`events[${turn}].ignitions[${index}] cell is unknown`);
      }
      integer(ignition.intensity, 1, `events[${turn}].ignitions[${index}].intensity`);
    }
  }
  return structuredClone(incident);
}

function prepareTurn(state) {
  const event = state.incident.events[state.turn];
  state.weather = structuredClone(event.weather);
  for (const ignition of event.ignitions) {
    const cell = state.cells.get(ignition.cell);
    if (cell.status === "clear") {
      cell.status = "burning";
      cell.intensity = ignition.intensity;
      cell.burn_left = cell.fuel;
    } else if (cell.status === "burning") {
      cell.intensity = Math.max(cell.intensity, ignition.intensity);
    }
  }
}

export function createState(rawIncident) {
  const incident = validateIncident(rawIncident);
  const cells = new Map();
  for (const cell of incident.cells) {
    cells.set(cell.id, {
      id: cell.id,
      fuel: cell.fuel,
      structure: cell.structure,
      neighbors: [...cell.neighbors],
      status: "clear",
      intensity: 0,
      burn_left: 0,
    });
  }
  const state = {
    incident,
    turn: 0,
    resources: { ...incident.resources },
    cells,
    held: [],
    lost: [],
    weather: null,
    failed: null,
  };
  prepareTurn(state);
  return state;
}

function heldStructures(state) {
  return [...state.cells.values()].filter(
    (cell) => cell.structure > 0 && cell.status !== "black",
  );
}

function lostStructures(state) {
  return [...state.cells.values()].filter(
    (cell) => cell.structure > 0 && cell.status === "black",
  );
}

function scoreState(state) {
  let score = 0;
  for (const cell of heldStructures(state)) score += cell.structure * 110;
  for (const cell of lostStructures(state)) score -= cell.structure * 90;
  for (const cell of state.cells.values()) {
    if (cell.status === "clear" || cell.status === "break") score += 4;
    if (cell.status === "black" && cell.structure === 0) score += 1;
  }
  score += state.resources.water + state.resources.reserve_water;
  score += Math.max(0, state.resources.heat_limit - state.resources.heat) * 2;
  score += state.resources.line_charges * 6;
  return score;
}

export function observationFor(state) {
  return {
    type: "ember_observation",
    turn_id: `${state.incident.incident_id}:${state.turn}`,
    turn: state.turn,
    total_turns: state.incident.turns,
    incident_id: state.incident.incident_id,
    weather: structuredClone(state.weather),
    resources: { ...state.resources },
    spread_threshold: state.incident.spread_threshold,
    cells: [...state.cells.values()].map((cell) => ({
      id: cell.id,
      fuel: cell.fuel,
      structure: cell.structure,
      neighbors: [...cell.neighbors],
      status: cell.status,
      intensity: cell.intensity,
      burn_left: cell.burn_left,
    })),
    held: heldStructures(state).length,
    lost: lostStructures(state).length,
    required_holds: state.incident.required_holds,
    minimum_score: state.incident.minimum_score,
    score: scoreState(state),
  };
}

function ignite(cell, intensity) {
  cell.status = "burning";
  cell.intensity = intensity;
  cell.burn_left = cell.fuel;
}

export function applyAction(state, rawAction) {
  if (state.failed) throw new Error("incident already failed");
  const action = closedObject(rawAction, ["type", "turn_id", "drop", "cut", "crew"], "action");
  if (
    action.type !== "desk_action" ||
    action.turn_id !== `${state.incident.incident_id}:${state.turn}`
  ) {
    throw new Error("action type or turn_id is invalid");
  }

  const drop = closedObject(action.drop, ["cell", "intensity"], "drop");
  integer(drop.intensity, 0, "drop.intensity");
  if (drop.intensity > 3) throw new Error("drop.intensity cannot exceed 3");
  if (drop.intensity === 0) {
    if (drop.cell !== null) throw new Error("drop.cell must be null at zero intensity");
  } else {
    if (!state.cells.has(drop.cell)) throw new Error("drop.cell is unknown");
  }

  const cut = closedObject(action.cut, ["cell"], "cut");
  if (cut.cell !== null && !state.cells.has(cut.cell)) {
    throw new Error("cut.cell is unknown");
  }

  const crewJobs = new Set(["cool_tank", "reload", "service_line", "watch"]);
  if (typeof action.crew !== "string" || !crewJobs.has(action.crew)) {
    throw new Error("crew job is invalid");
  }

  const resources = state.resources;

  if (drop.intensity > 0) {
    if (resources.water < drop.intensity) throw new Error("not enough water for drop");
    const target = state.cells.get(drop.cell);
    if (target.status !== "burning") throw new Error("drop target is not burning");
    resources.water -= drop.intensity;
    resources.heat += drop.intensity;
    target.burn_left -= drop.intensity * 2;
    target.intensity = Math.max(1, target.intensity - 1);
    if (target.burn_left <= 0) {
      target.status = "clear";
      target.intensity = 0;
      target.burn_left = 0;
    }
  }

  if (cut.cell !== null) {
    if (resources.line_charges < 1) throw new Error("no line charges remain");
    const target = state.cells.get(cut.cell);
    if (target.status !== "clear") throw new Error("cut target must be clear ground");
    resources.line_charges -= 1;
    target.status = "break";
  }

  if (action.crew === "cool_tank") {
    resources.heat = Math.max(0, resources.heat - 5);
  } else if (action.crew === "reload") {
    const amount = Math.min(
      5,
      resources.reserve_water,
      resources.water_capacity - resources.water,
    );
    resources.reserve_water -= amount;
    resources.water += amount;
  } else if (action.crew === "service_line") {
    resources.line_charges = Math.min(
      resources.line_capacity,
      resources.line_charges + 1,
    );
  }

  if (resources.heat > resources.heat_limit) {
    state.failed = "desk_overwhelmed";
    return;
  }

  for (const cell of state.cells.values()) {
    if (cell.status !== "burning") continue;
    cell.burn_left -= 1;
    if (cell.burn_left <= 0) {
      cell.status = "black";
      cell.intensity = 0;
      cell.burn_left = 0;
    }
  }

  const weather = state.weather;
  const ignitions = [];
  for (const cell of state.cells.values()) {
    if (cell.status !== "burning") continue;
    for (const neighborId of cell.neighbors) {
      const neighbor = state.cells.get(neighborId);
      if (neighbor.status !== "clear") continue;
      let pressure = weather.dryness + cell.intensity;
      if (weather.wind_to === neighborId) pressure += weather.wind_force;
      if (pressure >= state.incident.spread_threshold) {
        ignitions.push({
          cell: neighbor,
          intensity: Math.max(1, 1 + Math.floor(weather.dryness / 2)),
        });
      }
    }
  }
  for (const entry of ignitions) {
    if (entry.cell.status === "clear") ignite(entry.cell, entry.intensity);
  }

  state.turn += 1;
  if (state.turn < state.incident.turns) prepareTurn(state);
}

export function incidentResult(state) {
  const held = heldStructures(state).length;
  const score = scoreState(state);
  if (state.failed) {
    return {
      status: "failed",
      end_reason: state.failed,
      held,
      lost: lostStructures(state).length,
      score,
      incident_id: state.incident.incident_id,
    };
  }
  if (state.turn < state.incident.turns) {
    return {
      status: "active",
      end_reason: null,
      held,
      lost: lostStructures(state).length,
      score,
      incident_id: state.incident.incident_id,
    };
  }
  const won =
    held >= state.incident.required_holds && score >= state.incident.minimum_score;
  return {
    status: won ? "complete" : "failed",
    end_reason: won ? "fire_held" : "fire_escaped",
    held,
    lost: lostStructures(state).length,
    required_holds: state.incident.required_holds,
    minimum_score: state.incident.minimum_score,
    score,
    incident_id: state.incident.incident_id,
  };
}
