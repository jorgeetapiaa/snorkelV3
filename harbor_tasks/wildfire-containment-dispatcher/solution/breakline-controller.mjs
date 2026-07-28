import { createInterface } from "node:readline";

const CREW_JOBS = ["cool_tank", "reload", "service_line", "watch"];

function clone(value) {
  return structuredClone(value);
}

function simulate(observation, drop, cut, crew) {
  const resources = clone(observation.resources);
  const cells = new Map(observation.cells.map((cell) => [cell.id, clone(cell)]));

  if (drop.intensity > 0) {
    if (resources.water < drop.intensity) return null;
    const target = cells.get(drop.cell);
    if (!target || target.status !== "burning") return null;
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
    if (resources.line_charges < 1) return null;
    const target = cells.get(cut.cell);
    if (!target || target.status !== "clear") return null;
    resources.line_charges -= 1;
    target.status = "break";
  }

  if (crew === "cool_tank") resources.heat = Math.max(0, resources.heat - 5);
  else if (crew === "reload") {
    const amount = Math.min(
      5,
      resources.reserve_water,
      resources.water_capacity - resources.water,
    );
    resources.reserve_water -= amount;
    resources.water += amount;
  } else if (crew === "service_line") {
    resources.line_charges = Math.min(resources.line_capacity, resources.line_charges + 1);
  }

  if (resources.heat > resources.heat_limit) return null;

  for (const cell of cells.values()) {
    if (cell.status !== "burning") continue;
    cell.burn_left -= 1;
    if (cell.burn_left <= 0) {
      cell.status = "black";
      cell.intensity = 0;
      cell.burn_left = 0;
    }
  }

  const weather = observation.weather;
  const pending = [];
  for (const cell of cells.values()) {
    if (cell.status !== "burning") continue;
    for (const neighborId of cell.neighbors) {
      const neighbor = cells.get(neighborId);
      if (!neighbor || neighbor.status !== "clear") continue;
      let pressure = weather.dryness + cell.intensity;
      if (weather.wind_to === neighborId) pressure += weather.wind_force;
      if (pressure >= observation.spread_threshold) {
        pending.push({
          id: neighborId,
          intensity: Math.max(1, 1 + Math.floor(weather.dryness / 2)),
        });
      }
    }
  }
  for (const entry of pending) {
    const neighbor = cells.get(entry.id);
    if (neighbor.status === "clear") {
      neighbor.status = "burning";
      neighbor.intensity = entry.intensity;
      neighbor.burn_left = neighbor.fuel;
    }
  }

  let held = 0;
  let lost = 0;
  let score = 0;
  for (const cell of cells.values()) {
    if (cell.structure > 0) {
      if (cell.status === "black") {
        lost += 1;
        score -= cell.structure * 90;
      } else {
        held += 1;
        score += cell.structure * 110;
      }
    }
    if (cell.status === "clear" || cell.status === "break") score += 4;
    if (cell.status === "black" && cell.structure === 0) score += 1;
  }
  score += resources.water + resources.reserve_water;
  score += Math.max(0, resources.heat_limit - resources.heat) * 2;
  score += resources.line_charges * 6;
  return { resources, cells, held, lost, score };
}

function dropOptions(observation) {
  const options = [{ cell: null, intensity: 0 }];
  for (const cell of observation.cells) {
    if (cell.status !== "burning") continue;
    for (let intensity = 1; intensity <= 3; intensity += 1) {
      if (intensity <= observation.resources.water) {
        options.push({ cell: cell.id, intensity });
      }
    }
  }
  return options;
}

function cutOptions(observation) {
  const options = [{ cell: null }];
  if (observation.resources.line_charges < 1) return options;
  const burningNeighbors = new Set();
  for (const cell of observation.cells) {
    if (cell.status !== "burning") continue;
    for (const neighbor of cell.neighbors) burningNeighbors.add(neighbor);
  }
  if (observation.weather.wind_to) burningNeighbors.add(observation.weather.wind_to);
  for (const cell of observation.cells) {
    if (cell.status !== "clear") continue;
    if (burningNeighbors.has(cell.id) || cell.structure > 0) {
      options.push({ cell: cell.id });
    }
  }
  // Always allow cutting any clear cell as fallback candidates (capped)
  if (options.length < 4) {
    for (const cell of observation.cells) {
      if (cell.status === "clear" && !options.some((entry) => entry.cell === cell.id)) {
        options.push({ cell: cell.id });
        if (options.length >= 8) break;
      }
    }
  }
  return options;
}

function rank(result, observation) {
  if (!result) return -1e18;
  let value = result.score * 10;
  value += result.held * 5000;
  value -= result.lost * 8000;
  for (const cell of result.cells.values()) {
    if (cell.structure > 0 && cell.status === "burning") {
      value -= cell.structure * 200 + (4 - Math.min(4, cell.burn_left)) * 150;
    }
    if (cell.status === "burning") value -= 20 * cell.intensity;
  }
  value += result.resources.water * 3;
  value += result.resources.line_charges * 15;
  value -= Math.max(0, result.resources.heat - 3) * 25;
  if (result.held < observation.required_holds) value -= 2000;
  return value;
}

function chooseAction(observation) {
  let best = null;
  let bestScore = -1e18;
  for (const drop of dropOptions(observation)) {
    for (const cut of cutOptions(observation)) {
      for (const crew of CREW_JOBS) {
        // Prefer cooling when hot, reload when dry, service when empty lines
        if (
          crew === "cool_tank" &&
          observation.resources.heat < 4 &&
          drop.intensity === 0
        ) {
          continue;
        }
        const result = simulate(observation, drop, cut, crew);
        const score = rank(result, observation);
        if (score > bestScore) {
          bestScore = score;
          best = { drop, cut, crew };
        }
      }
    }
  }
  if (!best) {
    return {
      type: "desk_action",
      turn_id: observation.turn_id,
      drop: { cell: null, intensity: 0 },
      cut: { cell: null },
      crew: "watch",
    };
  }
  return {
    type: "desk_action",
    turn_id: observation.turn_id,
    drop: best.drop,
    cut: best.cut,
    crew: best.crew,
  };
}

const reader = createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of reader) {
  if (!line.trim()) continue;
  const observation = JSON.parse(line);
  const action = chooseAction(observation);
  process.stdout.write(`${JSON.stringify(action)}\n`);
}
