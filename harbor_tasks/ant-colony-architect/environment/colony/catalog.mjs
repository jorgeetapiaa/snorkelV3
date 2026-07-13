export const CASTES = Object.freeze({
  forager: Object.freeze({ food_cost: 1, toughness: 8, value: 2 }),
  soldier: Object.freeze({ food_cost: 1, toughness: 14, value: 3 }),
  major: Object.freeze({ food_cost: 3, toughness: 26, value: 8 }),
});

export const SOLDIER_ATTACK = 5;
export const MAJOR_OFFENSE_PER = 0.05;
export const MAJOR_OFFENSE_CAP = 0.4;
export const MAJOR_REGEN_PER = 0.5;

export const GALLERIES = Object.freeze(["fortress", "chemical", "network"]);

export const CHAMBERS = Object.freeze({
  palisade: Object.freeze({ gallery: "fortress", depth: 1, effect: Object.freeze({ armor: 2 }) }),
  moat: Object.freeze({ gallery: "fortress", depth: 2, effect: Object.freeze({ dr: 0.08 }) }),
  vault: Object.freeze({ gallery: "fortress", depth: 3, effect: Object.freeze({ tough: 15 }) }),
  formic: Object.freeze({ gallery: "chemical", depth: 1, effect: Object.freeze({ flat: 2 }) }),
  acid: Object.freeze({ gallery: "chemical", depth: 2, effect: Object.freeze({ pct: 0.02 }) }),
  spore: Object.freeze({ gallery: "chemical", depth: 3, effect: Object.freeze({ dot: 4 }) }),
  galleries: Object.freeze({
    gallery: "network",
    depth: 1,
    effect: Object.freeze({ initiative: 2 }),
  }),
  broodcomb: Object.freeze({
    gallery: "network",
    depth: 2,
    effect: Object.freeze({ strike: 0.1 }),
  }),
  warren: Object.freeze({ gallery: "network", depth: 3, effect: Object.freeze({ burst: 1 }) }),
});

export const GALLERY_DEPTH = Object.freeze(
  Object.fromEntries(
    GALLERIES.map((gallery) => [
      gallery,
      Object.freeze(
        Object.fromEntries(
          Object.entries(CHAMBERS)
            .filter(([, chamber]) => chamber.gallery === gallery)
            .map(([id, chamber]) => [chamber.depth, id]),
        ),
      ),
    ]),
  ),
);

export function colonyValue(castes) {
  return (
    castes.foragers * CASTES.forager.value +
    castes.soldiers * CASTES.soldier.value +
    castes.majors * CASTES.major.value
  );
}

export function chamberLevel(chambers, id) {
  return chambers[id] || 0;
}

export function specializedGallery(chambers) {
  for (const [id, chamber] of Object.entries(CHAMBERS)) {
    if (chamber.depth >= 2 && chamberLevel(chambers, id) > 0) return chamber.gallery;
  }
  return null;
}

export function digCost(chambers, id) {
  return chamberLevel(chambers, id) + 1;
}

export function canDig(chambers, id) {
  const chamber = CHAMBERS[id];
  if (!chamber) return { ok: false, reason: `unknown chamber ${id}` };
  if (chamber.depth === 1) return { ok: true, reason: null };

  const depthOne = GALLERY_DEPTH[chamber.gallery][1];
  const depthTwo = GALLERY_DEPTH[chamber.gallery][2];
  if (chamber.depth === 2 && chamberLevel(chambers, depthOne) < 1) {
    return { ok: false, reason: `requires ${depthOne}` };
  }
  if (chamber.depth === 3 && chamberLevel(chambers, depthTwo) < 1) {
    return { ok: false, reason: `requires ${depthTwo}` };
  }

  const specialization = specializedGallery(chambers);
  if (specialization !== null && specialization !== chamber.gallery) {
    return { ok: false, reason: `deep gallery sealed by ${specialization}` };
  }
  return { ok: true, reason: null };
}
