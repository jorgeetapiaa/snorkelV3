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

export function validateVoyage(raw) {
  const voyage = closedObject(
    raw,
    [
      "voyage_id",
      "sectors",
      "turns",
      "required_saves",
      "minimum_score",
      "resources",
      "events",
    ],
    "voyage",
  );
  if (typeof voyage.voyage_id !== "string" || !voyage.voyage_id) {
    throw new Error("voyage_id must be a nonempty string");
  }
  if (
    !Array.isArray(voyage.sectors) ||
    voyage.sectors.length < 3 ||
    new Set(voyage.sectors).size !== voyage.sectors.length ||
    !voyage.sectors.every((sector) => typeof sector === "string" && sector)
  ) {
    throw new Error("sectors must contain unique names");
  }
  integer(voyage.turns, 1, "turns");
  integer(voyage.required_saves, 1, "required_saves");
  integer(voyage.minimum_score, 0, "minimum_score");
  const resources = closedObject(
    voyage.resources,
    [
      "fuel",
      "fuel_capacity",
      "reserve_fuel",
      "heat",
      "heat_limit",
      "lens_integrity",
      "lens_max",
      "tower_integrity",
      "tower_max",
      "horn_charges",
      "horn_capacity",
    ],
    "resources",
  );
  for (const key of Object.keys(resources)) integer(resources[key], 0, `resources.${key}`);
  if (
    resources.fuel > resources.fuel_capacity ||
    resources.heat > resources.heat_limit ||
    resources.lens_integrity > resources.lens_max ||
    resources.tower_integrity > resources.tower_max ||
    resources.horn_charges > resources.horn_capacity
  ) {
    throw new Error("initial resources exceed their capacities");
  }
  if (!Array.isArray(voyage.events) || voyage.events.length !== voyage.turns) {
    throw new Error("events must contain exactly turns entries");
  }
  const shipIds = new Set();
  let ships = 0;
  for (const [turn, rawEvent] of voyage.events.entries()) {
    const event = closedObject(rawEvent, ["weather", "arrivals"], `events[${turn}]`);
    const weather = closedObject(
      event.weather,
      ["fog", "wind", "lightning", "current_shift"],
      `events[${turn}].weather`,
    );
    integer(weather.fog, 0, `events[${turn}].weather.fog`);
    integer(weather.wind, 0, `events[${turn}].weather.wind`);
    integer(weather.lightning, 0, `events[${turn}].weather.lightning`);
    if (!Number.isInteger(weather.current_shift)) {
      throw new Error(`events[${turn}].weather.current_shift must be an integer`);
    }
    if (!Array.isArray(event.arrivals)) throw new Error(`events[${turn}].arrivals must be an array`);
    for (const [index, rawShip] of event.arrivals.entries()) {
      const ship = closedObject(
        rawShip,
        ["id", "sector", "distance", "required_guidance", "priority"],
        `events[${turn}].arrivals[${index}]`,
      );
      if (
        typeof ship.id !== "string" ||
        !ship.id ||
        shipIds.has(ship.id) ||
        !voyage.sectors.includes(ship.sector)
      ) {
        throw new Error(`events[${turn}].arrivals[${index}] has an invalid id or sector`);
      }
      shipIds.add(ship.id);
      integer(ship.distance, 1, `${ship.id}.distance`);
      integer(ship.required_guidance, 1, `${ship.id}.required_guidance`);
      integer(ship.priority, 1, `${ship.id}.priority`);
      if (turn + ship.distance > voyage.turns) {
        throw new Error(`${ship.id} cannot resolve before the voyage ends`);
      }
      ships += 1;
    }
  }
  if (voyage.required_saves > ships) throw new Error("required_saves exceeds ship count");
  return structuredClone(voyage);
}

function shiftSector(sectors, sector, amount) {
  const index = sectors.indexOf(sector);
  const shifted = ((index + amount) % sectors.length + sectors.length) % sectors.length;
  return sectors[shifted];
}

function prepareTurn(state) {
  const event = state.voyage.events[state.turn];
  for (const ship of event.arrivals) {
    state.active.push({ ...structuredClone(ship), guidance: 0 });
  }
  if (event.weather.current_shift !== 0) {
    for (const ship of state.active) {
      ship.sector = shiftSector(state.voyage.sectors, ship.sector, event.weather.current_shift);
    }
  }
  state.weather = structuredClone(event.weather);
}

export function createState(rawVoyage) {
  const voyage = validateVoyage(rawVoyage);
  const state = {
    voyage,
    turn: 0,
    resources: { ...voyage.resources, horn_cooldown: 0 },
    active: [],
    saved: [],
    lost: [],
    weather: null,
    failed: null,
  };
  prepareTurn(state);
  return state;
}

function scoreState(state) {
  let score = 0;
  for (const ship of state.saved) {
    score += ship.priority * 120 + Math.max(0, ship.guidance - ship.required_guidance) * 2;
  }
  for (const ship of state.lost) score -= ship.priority * 80;
  score += state.resources.lens_integrity * 4;
  score += state.resources.tower_integrity * 4;
  score += state.resources.fuel + state.resources.reserve_fuel;
  return score;
}

export function observationFor(state) {
  return {
    type: "lighthouse_observation",
    turn_id: `${state.voyage.voyage_id}:${state.turn}`,
    turn: state.turn,
    total_turns: state.voyage.turns,
    voyage_id: state.voyage.voyage_id,
    sectors: [...state.voyage.sectors],
    weather: structuredClone(state.weather),
    resources: { ...state.resources },
    active_ships: structuredClone(state.active),
    saved: state.saved.length,
    lost: state.lost.length,
    required_saves: state.voyage.required_saves,
    minimum_score: state.voyage.minimum_score,
    score: scoreState(state),
  };
}

export function applyAction(state, rawAction) {
  const action = closedObject(rawAction, ["type", "turn_id", "beam", "horn", "crew"], "action");
  if (action.type !== "keeper_action" || action.turn_id !== `${state.voyage.voyage_id}:${state.turn}`) {
    throw new Error("action type or turn_id is invalid");
  }
  const beam = closedObject(action.beam, ["sector", "intensity"], "beam");
  integer(beam.intensity, 0, "beam.intensity");
  if (beam.intensity > 3) throw new Error("beam.intensity cannot exceed 3");
  if (beam.intensity === 0) {
    if (beam.sector !== null) throw new Error("beam.sector must be null at zero intensity");
  } else if (!state.voyage.sectors.includes(beam.sector)) {
    throw new Error("beam.sector is unknown");
  }
  if (state.resources.fuel < beam.intensity) throw new Error("beam uses unavailable fuel");
  if (action.horn !== null && typeof action.horn !== "string") {
    throw new Error("horn must be a ship id or null");
  }
  if (
    !["cool_lens", "repair_lens", "brace_tower", "refuel", "service_horn", "watch"].includes(
      action.crew,
    )
  ) {
    throw new Error("crew action is unknown");
  }

  state.resources.fuel -= beam.intensity;
  if (beam.intensity > 0) {
    const beamPower = beam.intensity * Math.max(1, 4 - state.weather.fog);
    for (const ship of state.active) {
      if (ship.sector === beam.sector) ship.guidance += beamPower;
    }
  }

  if (action.horn !== null) {
    const ship = state.active.find((candidate) => candidate.id === action.horn);
    if (!ship) throw new Error("horn names a ship that is not active");
    if (state.resources.horn_charges <= 0 || state.resources.horn_cooldown > 0) {
      throw new Error("horn is unavailable");
    }
    state.resources.horn_charges -= 1;
    state.resources.horn_cooldown = 2;
    ship.guidance += 2 + state.weather.fog;
  }

  let braced = false;
  if (action.crew === "cool_lens") {
    state.resources.heat = Math.max(0, state.resources.heat - 6);
  } else if (action.crew === "repair_lens") {
    state.resources.lens_integrity = Math.min(
      state.resources.lens_max,
      state.resources.lens_integrity + 3,
    );
  } else if (action.crew === "brace_tower") {
    braced = true;
  } else if (action.crew === "refuel") {
    const amount = Math.min(
      6,
      state.resources.reserve_fuel,
      state.resources.fuel_capacity - state.resources.fuel,
    );
    state.resources.reserve_fuel -= amount;
    state.resources.fuel += amount;
  } else if (action.crew === "service_horn") {
    state.resources.horn_charges = Math.min(
      state.resources.horn_capacity,
      state.resources.horn_charges + 1,
    );
  }

  state.resources.heat += beam.intensity * 2 + state.weather.lightning;
  if (state.resources.heat > state.resources.heat_limit) {
    state.resources.lens_integrity -= state.resources.heat - state.resources.heat_limit;
    state.resources.heat = state.resources.heat_limit;
  }
  if (beam.intensity > 0) {
    state.resources.lens_integrity -= state.weather.lightning;
  }
  const windDamage = Math.max(0, state.weather.wind - 2 - (braced ? 3 : 0));
  state.resources.tower_integrity -= windDamage;
  state.resources.horn_cooldown = Math.max(0, state.resources.horn_cooldown - 1);

  if (state.resources.lens_integrity <= 0) state.failed = "lens_shattered";
  if (state.resources.tower_integrity <= 0) state.failed = "tower_fallen";

  const remaining = [];
  for (const ship of state.active) {
    ship.distance -= 1;
    if (ship.distance > 0) {
      remaining.push(ship);
    } else if (ship.guidance >= ship.required_guidance) {
      state.saved.push(ship);
    } else {
      state.lost.push(ship);
    }
  }
  state.active = remaining;
  state.turn += 1;
  if (!state.failed && state.turn < state.voyage.turns) prepareTurn(state);
}

export function voyageResult(state) {
  const finished = state.turn >= state.voyage.turns;
  const secure =
    finished &&
    !state.failed &&
    state.active.length === 0 &&
    state.saved.length >= state.voyage.required_saves;
  return {
    status: state.failed ? "failed" : finished ? "complete" : "running",
    end_reason: state.failed ?? (secure ? "harbor_secure" : finished ? "ships_lost" : null),
    voyage_id: state.voyage.voyage_id,
    turn: state.turn,
    saved: state.saved.length,
    lost: state.lost.length,
    required_saves: state.voyage.required_saves,
    lens_integrity: state.resources.lens_integrity,
    tower_integrity: state.resources.tower_integrity,
    score: scoreState(state),
  };
}
