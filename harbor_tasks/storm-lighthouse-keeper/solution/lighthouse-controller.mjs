import { createInterface } from "node:readline";

const CREW_JOBS = [
  "cool_lens",
  "repair_lens",
  "brace_tower",
  "refuel",
  "service_horn",
  "watch",
];

function simulate(observation, beam, horn, crew) {
  const resources = structuredClone(observation.resources);
  const ships = structuredClone(observation.active_ships);
  resources.fuel -= beam.intensity;
  if (resources.fuel < 0) return null;

  if (beam.intensity > 0) {
    const gain = beam.intensity * Math.max(1, 4 - observation.weather.fog);
    for (const ship of ships) {
      if (ship.sector === beam.sector) ship.guidance += gain;
    }
  }

  if (horn !== null) {
    const ship = ships.find((candidate) => candidate.id === horn);
    if (!ship || resources.horn_charges <= 0 || resources.horn_cooldown > 0) return null;
    resources.horn_charges -= 1;
    resources.horn_cooldown = 2;
    ship.guidance += 2 + observation.weather.fog;
  }

  let braced = false;
  if (crew === "cool_lens") {
    resources.heat = Math.max(0, resources.heat - 6);
  } else if (crew === "repair_lens") {
    resources.lens_integrity = Math.min(resources.lens_max, resources.lens_integrity + 3);
  } else if (crew === "brace_tower") {
    braced = true;
  } else if (crew === "refuel") {
    const amount = Math.min(6, resources.reserve_fuel, resources.fuel_capacity - resources.fuel);
    resources.reserve_fuel -= amount;
    resources.fuel += amount;
  } else if (crew === "service_horn") {
    resources.horn_charges = Math.min(resources.horn_capacity, resources.horn_charges + 1);
  }

  resources.heat += beam.intensity * 2 + observation.weather.lightning;
  if (resources.heat > resources.heat_limit) {
    resources.lens_integrity -= resources.heat - resources.heat_limit;
    resources.heat = resources.heat_limit;
  }
  if (beam.intensity > 0) resources.lens_integrity -= observation.weather.lightning;
  resources.tower_integrity -= Math.max(
    0,
    observation.weather.wind - 2 - (braced ? 3 : 0),
  );
  resources.horn_cooldown = Math.max(0, resources.horn_cooldown - 1);
  if (resources.lens_integrity <= 0 || resources.tower_integrity <= 0) return null;

  const active = [];
  const saved = [];
  const lost = [];
  for (const ship of ships) {
    ship.distance -= 1;
    if (ship.distance > 0) active.push(ship);
    else if (ship.guidance >= ship.required_guidance) saved.push(ship);
    else lost.push(ship);
  }
  return { resources, active, saved, lost };
}

function actionOptions(observation) {
  const beams = [{ sector: null, intensity: 0 }];
  const relevantSectors = [...new Set(observation.active_ships.map((ship) => ship.sector))];
  for (const sector of relevantSectors) {
    for (let intensity = 1; intensity <= 3; intensity += 1) {
      if (intensity <= observation.resources.fuel) beams.push({ sector, intensity });
    }
  }
  const horns =
    observation.resources.horn_charges > 0 && observation.resources.horn_cooldown === 0
      ? [null, ...observation.active_ships.map((ship) => ship.id)]
      : [null];
  const options = [];
  for (const beam of beams) {
    for (const horn of horns) {
      for (const crew of CREW_JOBS) {
        const result = simulate(observation, beam, horn, crew);
        if (result) options.push({ beam, horn, crew, result });
      }
    }
  }
  return options;
}

function nextObservation(observation, result) {
  return {
    ...observation,
    turn: observation.turn + 1,
    turn_id: `${observation.voyage_id}:forecast-${observation.turn + 1}`,
    resources: result.resources,
    active_ships: result.active,
    saved: observation.saved + result.saved.length,
    lost: observation.lost + result.lost.length,
    weather: {
      fog: 1,
      wind: 2,
      lightning: 0,
      current_shift: 0,
    },
  };
}

function nodeValue(node, root) {
  const savedPriority = node.saved.reduce((sum, ship) => sum + ship.priority, 0);
  const lostPriority = node.lost.reduce((sum, ship) => sum + ship.priority, 0);
  let value =
    node.saved.length * 1_000_000_000 +
    savedPriority * 20_000_000 -
    node.lost.length * 1_200_000_000 -
    lostPriority * 30_000_000;
  for (const ship of node.observation.active_ships) {
    const credited = Math.min(ship.guidance, ship.required_guidance);
    const need = ship.required_guidance - credited;
    value += (credited / ship.required_guidance) * ship.priority * 2_000_000;
    value -= (need / Math.max(1, ship.distance)) * ship.priority * 80_000;
  }
  const resources = node.observation.resources;
  value += Math.min(resources.lens_integrity, resources.tower_integrity) * 300_000;
  value += (resources.lens_integrity + resources.tower_integrity) * 60_000;
  value += (resources.fuel + resources.reserve_fuel) * 25_000;
  value += resources.fuel * 20_000 + resources.horn_charges * 45_000;
  value -= resources.heat * 25_000;
  if (
    root.weather.wind >= 5 &&
    node.first?.crew === "brace_tower"
  ) {
    value += 15_000_000;
  }
  const savesStillNeeded = Math.max(
    0,
    root.required_saves - root.saved - node.saved.length,
  );
  if (savesStillNeeded > 0) {
    const fuelDeficit = Math.max(
      0,
      savesStillNeeded * 4 - resources.fuel - resources.reserve_fuel,
    );
    const structureReserve = Math.max(4, savesStillNeeded + 2);
    const lensDeficit = Math.max(0, structureReserve - resources.lens_integrity);
    const towerDeficit = Math.max(0, structureReserve - resources.tower_integrity);
    value -= fuelDeficit * 3_000_000;
    value -= (lensDeficit + towerDeficit) * 2_000_000;
  }
  return value;
}

function nodeKey(node) {
  const observation = node.observation;
  return JSON.stringify([
    observation.turn,
    observation.resources,
    observation.active_ships.map((ship) => [
      ship.id,
      ship.distance,
      ship.guidance,
      ship.sector,
    ]),
    node.saved.map((ship) => ship.id).sort(),
    node.lost.map((ship) => ship.id).sort(),
  ]);
}

function chooseAction(observation) {
  if (observation.active_ships.length === 0) {
    const resources = observation.resources;
    let crew = "watch";
    if (observation.weather.wind >= 5 && resources.tower_integrity <= 8) {
      crew = "brace_tower";
    } else if (resources.fuel <= 5 && resources.reserve_fuel > 0) {
      crew = "refuel";
    } else if (
      resources.heat + observation.weather.lightning >=
      resources.heat_limit - 2
    ) {
      crew = "cool_lens";
    } else if (resources.lens_integrity <= Math.ceil(resources.lens_max / 2)) {
      crew = "repair_lens";
    } else if (resources.horn_charges < resources.horn_capacity) {
      crew = "service_horn";
    } else if (observation.weather.wind > 2) {
      crew = "brace_tower";
    }
    return {
      type: "keeper_action",
      turn_id: observation.turn_id,
      beam: { sector: null, intensity: 0 },
      horn: null,
      crew,
    };
  }
  const horizon = Math.max(
    1,
    ...observation.active_ships.map((ship) => ship.distance),
  );
  let frontier = [
    {
      observation: structuredClone(observation),
      saved: [],
      lost: [],
      first: null,
    },
  ];

  for (let depth = 0; depth < horizon; depth += 1) {
    const candidates = new Map();
    for (const node of frontier) {
      if (node.observation.active_ships.length === 0) {
        candidates.set(nodeKey(node), node);
        continue;
      }
      for (const option of actionOptions(node.observation)) {
        const candidate = {
          observation: nextObservation(node.observation, option.result),
          saved: [...node.saved, ...option.result.saved],
          lost: [...node.lost, ...option.result.lost],
          first: node.first ?? {
            beam: option.beam,
            horn: option.horn,
            crew: option.crew,
          },
        };
        const key = nodeKey(candidate);
        const prior = candidates.get(key);
        if (!prior || nodeValue(candidate, observation) > nodeValue(prior, observation)) {
          candidates.set(key, candidate);
        }
      }
    }
    frontier = [...candidates.values()]
      .sort((left, right) => nodeValue(right, observation) - nodeValue(left, observation))
      .slice(0, 120);
    if (frontier.length === 0) break;
  }

  frontier.sort((left, right) => nodeValue(right, observation) - nodeValue(left, observation));
  let best = frontier[0]?.first;
  if (!best) {
    const fallback = actionOptions(observation)[0];
    if (!fallback) throw new Error("no legal keeper action preserves the lighthouse");
    best = { beam: fallback.beam, horn: fallback.horn, crew: fallback.crew };
  }
  return {
    type: "keeper_action",
    turn_id: observation.turn_id,
    beam: best.beam,
    horn: best.horn,
    crew: best.crew,
  };
}

const lines = createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of lines) {
  try {
    const observation = JSON.parse(line);
    process.stdout.write(`${JSON.stringify(chooseAction(observation))}\n`);
  } catch (error) {
    process.stderr.write(`${error.message}\n`);
    process.exitCode = 1;
    break;
  }
}
