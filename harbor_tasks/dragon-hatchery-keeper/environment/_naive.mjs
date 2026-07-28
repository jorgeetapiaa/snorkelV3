import { PENS, SPECIES } from "./hatchery/catalog.mjs";

// A "reasonable but non-defensive" agent policy:
// - feeds preferred meals to everyone while stores last (no rationing)
// - puts each dragon in its preferred pen (ignores weather safety mostly)
// - spends coal greedily to heat all warm-pen dragons on frost (no storm reserve)
// - prioritizes train/bond over rest (no defensive recovery)
// - broods existing eggs, nests eligible pairs greedily
// - answers crises correctly

function chooseCare(o) {
  const penRoom = { ...o.pen_capacity };
  const stores = { ...o.stores };
  const pens = new Map();
  for (const d of o.dragons) {
    const pref = SPECIES[d.species].pen;
    let pen = penRoom[pref] > 0 ? pref : PENS.find((p) => penRoom[p] > 0);
    penRoom[pen] -= 1;
    pens.set(d.id, pen);
  }

  // nest greedily: first two eligible adults not on cooldown
  const needed = o.target_hatchlings - o.hatched - o.eggs.length;
  let pair = null;
  if (needed > 0) {
    const ready = o.dragons.filter(
      (d) => d.age >= 3 && d.nest_cooldown === 0 && d.health >= 60 && d.trust >= 47 && d.temper <= 50,
    );
    if (ready.length >= 2) pair = { left: ready[0].id, right: ready[1].id };
  }
  const paired = new Set(pair ? [pair.left, pair.right] : []);

  const activity = new Map();
  let staff = o.staff_available;
  if (pair) {
    activity.set(pair.left, "nest");
    activity.set(pair.right, "nest");
    staff -= 2;
  }
  // brood existing eggs
  let brood = Math.min(o.eggs.length, staff);
  for (const d of o.dragons) {
    if (brood <= 0) break;
    if (paired.has(d.id) || activity.has(d.id)) continue;
    activity.set(d.id, "brood");
    brood -= 1;
    staff -= 1;
  }
  // train/bond greedily, no rest
  for (const d of o.dragons) {
    if (activity.has(d.id)) continue;
    if (staff > 0 && d.training < 80) {
      activity.set(d.id, "train");
      staff -= 1;
    } else if (staff > 0) {
      activity.set(d.id, "bond");
      staff -= 1;
    } else {
      activity.set(d.id, "rest");
    }
  }

  const assignments = o.dragons.map((d) => {
    const pref = SPECIES[d.species].meal;
    let meal = "none";
    if (stores[pref] > 0) {
      meal = pref;
      stores[pref] -= 1;
    }
    return { dragon_id: d.id, meal, pen: pens.get(d.id), activity: activity.get(d.id) || "rest" };
  });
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
