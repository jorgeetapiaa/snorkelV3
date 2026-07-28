import { PENS, SPECIES } from "./hatchery/catalog.mjs";

// A "healthy survivor" policy: prioritizes staying alive and hitting the hatch
// target with minimal training/bonding (so its score approximates the true
// survival floor - any competent survive+hatch run should score at least this).

function safePen(weather) {
  return weather === "frost" ? "warm" : weather === "heat" ? "cool" : weather === "rain" ? "grove" : null;
}

function chooseCare(o) {
  const penRoom = { ...o.pen_capacity };
  const stores = { ...o.stores };
  const safe = safePen(o.weather);
  // storm reserve: keep 2 coal per remaining day heuristic capped
  const remaining = o.days_total - o.day + 1;
  const coalReserve = Math.min(o.stores.coal, 2);
  let heatLeft = o.weather === "frost" ? Math.max(0, o.stores.coal - coalReserve) : 0;

  const byRisk = [...o.dragons].sort((a, b) => a.health - b.health || a.id.localeCompare(b.id));
  const pens = new Map();
  const heatedIds = new Set();
  for (const d of byRisk) {
    const pref = SPECIES[d.species].pen;
    let order;
    if (o.weather === "frost") order = heatLeft > 0 ? ["warm", pref, ...PENS] : [pref, "grove", "cool", "warm"];
    else if (safe) order = [safe, pref, ...PENS];
    else order = [pref, ...PENS];
    let pen = order.find((p) => penRoom[p] > 0) || PENS.find((p) => penRoom[p] > 0);
    penRoom[pen] -= 1;
    pens.set(d.id, pen);
    if (o.weather === "frost" && pen === "warm" && heatLeft > 0) {
      heatedIds.add(d.id);
      heatLeft -= 1;
    }
  }

  const needed = o.target_hatchlings - o.hatched - o.eggs.length;
  let pair = null;
  if (needed > 0 && o.day <= o.days_total - 3) {
    const ready = o.dragons
      .filter((d) => d.age >= 3 && d.nest_cooldown === 0 && d.health >= 60 && d.trust >= 46 && d.temper <= 50)
      .sort((a, b) => b.trust - a.trust || a.id.localeCompare(b.id));
    // only nest if staff can also brood existing eggs
    if (ready.length >= 2 && o.eggs.length + 2 <= o.staff_available) {
      pair = { left: ready[0].id, right: ready[1].id };
    }
  }
  const paired = new Set(pair ? [pair.left, pair.right] : []);

  const activity = new Map();
  let staff = o.staff_available;
  if (pair) {
    activity.set(pair.left, "nest");
    activity.set(pair.right, "nest");
    staff -= 2;
  }
  let brood = Math.min(o.eggs.length, staff);
  for (const d of o.dragons) {
    if (brood <= 0) break;
    if (activity.has(d.id)) continue;
    activity.set(d.id, "brood");
    brood -= 1;
    staff -= 1;
  }
  // bond only to keep future nesters eligible; otherwise rest
  for (const d of o.dragons) {
    if (activity.has(d.id)) continue;
    if (staff > 0 && d.trust < 48 && d.health >= 60) {
      activity.set(d.id, "bond");
      staff -= 1;
    } else {
      activity.set(d.id, "rest");
    }
  }

  // feed preferred, rationing lightly: feed hungriest first
  const feedOrder = [...o.dragons].sort((a, b) => b.hunger - a.hunger || a.health - b.health);
  const meals = new Map();
  for (const d of feedOrder) {
    const pref = SPECIES[d.species].meal;
    let meal = "none";
    if (stores[pref] > 0) {
      meal = pref;
      stores[pref] -= 1;
    } else {
      for (const m of ["meat", "fish", "herbs"]) {
        if (stores[m] > 0) {
          meal = m;
          stores[m] -= 1;
          break;
        }
      }
    }
    meals.set(d.id, meal);
  }

  const assignments = o.dragons.map((d) => ({
    dragon_id: d.id,
    meal: meals.get(d.id),
    pen: pens.get(d.id),
    activity: activity.get(d.id) || "rest",
  }));
  return { type: "care", day: o.day, assignments, pair };
}

function chooseResponse(o) {
  let choice = "observe";
  let target = null;
  if (o.event === "fever") {
    choice = "medicine";
    target = [...o.dragons].sort((a, b) => a.health - b.health)[0].id;
  } else if (o.event === "mites") choice = "fumigate";
  else if (o.event === "storm") choice = "reinforce";
  else if (o.event === "panic") {
    choice = "soothe";
    target = [...o.dragons].sort((a, b) => b.temper - a.temper)[0].id;
  } else if (o.event === "poachers") choice = "guard";
  return { type: "response", day: o.day, choice, target };
}

export { chooseCare, chooseResponse };
