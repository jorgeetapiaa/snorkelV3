import { PENS, SPECIES } from "./hatchery/catalog.mjs";

function coalReserve(observation) {
  const remaining = observation.days_total - observation.day + 1;
  const frostAhead = observation.weather_forecast
    .slice(observation.day - 1)
    .filter((entry) => entry === "frost").length;
  return Math.min(4, 2 + Math.floor(remaining / 6) + Math.floor(frostAhead / 4));
}

function heatBudget(observation) {
  if (observation.weather !== "frost") return 0;
  return Math.max(0, observation.stores.coal - coalReserve(observation));
}

function nestEligible(dragon, weather, willHeat) {
  let health = dragon.health;
  let trust = dragon.trust;
  let temper = dragon.temper;
  const preferred = SPECIES[dragon.species].pen;
  health = Math.min(100, health + 3);
  trust = Math.min(100, trust + 2);
  if (weather === "frost" && !(preferred === "warm" && willHeat)) health = Math.max(0, health - 6);
  if (weather === "heat" && preferred !== "cool") health = Math.max(0, health - 5);
  if (weather === "rain" && preferred !== "grove") temper = Math.min(100, temper + 4);
  return (
    dragon.age >= 3 &&
    dragon.nest_cooldown === 0 &&
    health >= 58 &&
    trust >= 45 &&
    temper <= 52
  );
}

function choosePair(observation, heatedIds) {
  const needed =
    observation.target_hatchlings - observation.hatched - observation.eggs.length;
  if (needed <= 0) return null;
  const latestNestDay = observation.days_total - 2;
  if (observation.day > latestNestDay) return null;
  const staffAfterNest = observation.staff_available - 2;
  if (observation.eggs.length > staffAfterNest && observation.day < latestNestDay) {
    return null;
  }
  const ready = observation.dragons
    .filter((dragon) => nestEligible(dragon, observation.weather, heatedIds.has(dragon.id)))
    .sort(
      (left, right) =>
        right.trust + right.health - (left.trust + left.health) ||
        left.id.localeCompare(right.id),
    );
  if (ready.length < 2) return null;
  // Nest earlier when still short on hatchlings.
  if (needed >= 2 && observation.day < 3 && ready[0].trust < 55) return null;
  return { left: ready[0].id, right: ready[1].id };
}

function penPriority(dragon, weather, heatLeft) {
  const preferred = SPECIES[dragon.species].pen;
  const safe =
    weather === "frost" ? "warm" : weather === "heat" ? "cool" : weather === "rain" ? "grove" : null;
  if (weather === "frost") {
    if (heatLeft > 0) return [...new Set(["warm", preferred, ...PENS])];
    return [...new Set([preferred, "cool", "grove", "warm"])];
  }
  if (safe) return [...new Set([safe, preferred, ...PENS])];
  return [...new Set([preferred, ...PENS])];
}

function mealFor(dragon, stores, herbReserve = 2) {
  const preferred = SPECIES[dragon.species].meal;
  const urgency = dragon.hunger >= 40 || dragon.health < 60;
  if (stores[preferred] > (preferred === "herbs" ? herbReserve : 0)) {
    stores[preferred] -= 1;
    return preferred;
  }
  for (const meal of ["meat", "fish", "herbs"]) {
    const minimum = meal === "herbs" ? herbReserve : 0;
    if (stores[meal] > minimum) {
      stores[meal] -= 1;
      return meal;
    }
  }
  if (urgency) {
    for (const meal of ["meat", "fish", "herbs"]) {
      if (stores[meal] > 0) {
        stores[meal] -= 1;
        return meal;
      }
    }
  }
  return "none";
}

function assignPens(observation) {
  const penRoom = { ...observation.pen_capacity };
  let heatLeft = heatBudget(observation);
  const heatedIds = new Set();
  const byRisk = [...observation.dragons].sort(
    (left, right) => left.health - right.health || right.temper - left.temper || left.id.localeCompare(right.id),
  );
  const pens = new Map();
  for (const dragon of byRisk) {
    const order = penPriority(dragon, observation.weather, heatLeft);
    let pen = order.find((candidate) => penRoom[candidate] > 0);
    if (!pen) pen = PENS.find((candidate) => penRoom[candidate] > 0);
    if (!pen) throw new Error(`no pen capacity left for ${dragon.id}`);
    penRoom[pen] -= 1;
    pens.set(dragon.id, pen);
    if (observation.weather === "frost" && pen === "warm" && heatLeft > 0) {
      heatedIds.add(dragon.id);
      heatLeft -= 1;
    }
  }
  return { pens, heatedIds };
}

export function chooseCare(observation) {
  const { pens, heatedIds } = assignPens(observation);
  const pair = choosePair(observation, heatedIds);
  const paired = new Set(pair ? [pair.left, pair.right] : []);
  const stores = { ...observation.stores };
  const activityFor = new Map();
  let staffLeft = observation.staff_available;

  if (pair) {
    activityFor.set(pair.left, "nest");
    activityFor.set(pair.right, "nest");
    staffLeft -= 2;
  }

  const broodCandidates = [...observation.dragons]
    .filter((dragon) => !paired.has(dragon.id))
    .sort((left, right) => left.health - right.health || left.id.localeCompare(right.id));
  let broodLeft = Math.min(observation.eggs.length, staffLeft, broodCandidates.length);
  for (const dragon of broodCandidates) {
    if (broodLeft <= 0) break;
    activityFor.set(dragon.id, "brood");
    broodLeft -= 1;
    staffLeft -= 1;
  }

  const remaining = [...observation.dragons]
    .filter((dragon) => !activityFor.has(dragon.id))
    .sort((left, right) => left.health - right.health || right.temper - left.temper || left.id.localeCompare(right.id));
  for (const dragon of remaining) {
    if (staffLeft > 0 && (dragon.trust < 52 || dragon.temper > 48)) {
      activityFor.set(dragon.id, "bond");
      staffLeft -= 1;
    } else if (staffLeft > 0 && dragon.health >= 66 && dragon.temper <= 52 && dragon.training < 75) {
      activityFor.set(dragon.id, "train");
      staffLeft -= 1;
    } else {
      activityFor.set(dragon.id, "rest");
    }
  }

  const herbReserve = observation.stores.herbs >= 4 ? 2 : observation.stores.herbs >= 2 ? 1 : 0;
  const feedOrder = [...observation.dragons].sort(
    (left, right) => right.hunger - left.hunger || left.health - right.health || left.id.localeCompare(right.id),
  );
  const meals = new Map();
  for (const dragon of feedOrder) {
    meals.set(dragon.id, mealFor(dragon, stores, herbReserve));
  }

  const assignments = observation.dragons.map((dragon) => ({
    dragon_id: dragon.id,
    meal: meals.get(dragon.id),
    pen: pens.get(dragon.id),
    activity: activityFor.get(dragon.id) || "rest",
  }));

  return { type: "care", day: observation.day, assignments, pair };
}

export function chooseResponse(observation) {
  let choice = "observe";
  let target = null;
  if (observation.event === "fever") {
    choice = "medicine";
    target = [...observation.dragons].sort((left, right) => left.health - right.health || left.id.localeCompare(right.id))[0].id;
  } else if (observation.event === "mites") {
    choice = "fumigate";
  } else if (observation.event === "storm") {
    choice = "reinforce";
  } else if (observation.event === "panic") {
    choice = "soothe";
    target = [...observation.dragons].sort((left, right) => right.temper - left.temper || left.id.localeCompare(right.id))[0].id;
  } else if (observation.event === "poachers") {
    choice = "guard";
  }
  return { type: "response", day: observation.day, choice, target };
}
