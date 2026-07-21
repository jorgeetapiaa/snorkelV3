import { PENS, SPECIES } from "./hatchery/catalog.mjs";

function choosePair(observation) {
  const needed =
    observation.target_hatchlings - observation.hatched - observation.eggs.length;
  if (needed <= 0) return null;
  const ready = observation.dragons
    .filter(
      (dragon) =>
        dragon.age >= 3 &&
        dragon.health >= 62 &&
        dragon.trust >= 45 &&
        dragon.temper <= 50 &&
        dragon.nest_cooldown === 0,
    )
    .sort(
      (left, right) =>
        right.trust + right.health - (left.trust + left.health) ||
        left.id.localeCompare(right.id),
    );
  if (ready.length < 2) return null;
  return { left: ready[0].id, right: ready[1].id };
}

function penOrder(dragon, weather) {
  const safe = weather === "frost" ? "warm" : weather === "heat" ? "cool" : weather === "rain" ? "grove" : null;
  return [...new Set([safe, SPECIES[dragon.species].pen, ...PENS].filter(Boolean))];
}

function mealFor(dragon, stores) {
  const preferred = SPECIES[dragon.species].meal;
  const reserve = preferred === "herbs" ? 2 : 0;
  if (stores[preferred] > reserve) {
    stores[preferred] -= 1;
    return preferred;
  }
  for (const meal of ["meat", "fish", "herbs"]) {
    const minimum = meal === "herbs" ? 2 : 0;
    if (stores[meal] > minimum) {
      stores[meal] -= 1;
      return meal;
    }
  }
  return "none";
}

export function chooseCare(observation) {
  const pair = choosePair(observation);
  const paired = new Set(pair ? [pair.left, pair.right] : []);
  const penRoom = { ...observation.pen_capacity };
  const stores = { ...observation.stores };
  let staff = observation.staff_available - paired.size;
  const assignments = [];
  const dragons = [...observation.dragons].sort(
    (left, right) => left.health - right.health || right.temper - left.temper,
  );

  for (const dragon of dragons) {
    const pen = penOrder(dragon, observation.weather).find((candidate) => penRoom[candidate] > 0);
    penRoom[pen] -= 1;
    let activity = "rest";
    if (paired.has(dragon.id)) {
      activity = "nest";
    } else if (staff > 0 && dragon.trust < 55) {
      activity = "bond";
      staff -= 1;
    } else if (staff > 0 && dragon.health >= 68 && dragon.temper <= 62) {
      activity = "train";
      staff -= 1;
    }
    assignments.push({
      dragon_id: dragon.id,
      meal: mealFor(dragon, stores),
      pen,
      activity,
    });
  }
  return { type: "care", day: observation.day, assignments, pair };
}

export function chooseResponse(observation) {
  let choice = "observe";
  let target = null;
  if (observation.event === "fever") {
    choice = "medicine";
    target = [...observation.dragons].sort((left, right) => left.health - right.health)[0].id;
  } else if (observation.event === "mites") {
    choice = "fumigate";
  } else if (observation.event === "storm") {
    choice = "reinforce";
  } else if (observation.event === "panic") {
    choice = "soothe";
    target = [...observation.dragons].sort((left, right) => right.temper - left.temper)[0].id;
  } else if (observation.event === "poachers") {
    choice = "guard";
  }
  return { type: "response", day: observation.day, choice, target };
}
