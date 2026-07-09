// Chamber tree. The colony digs chambers in three galleries, each a path of three
// depths. A depth-two chamber requires at least one level in its gallery's
// depth-one chamber, and a depth-three chamber requires its gallery's depth-two
// chamber. The tree is gated by a specialization lock-out: the moment the colony
// digs any level of a depth-two or depth-three chamber, that gallery becomes its
// specialization and the deeper chambers of the other two galleries are sealed for
// the rest of the run. Every gallery's depth-one chamber stays available, so a
// colony can dip shallowly into all three galleries but can only dig deep down one.
//
// Digging a chamber costs more for each level already held: taking a chamber from
// level L to level L+1 costs L+1 forage, so pouring forage into a single chamber
// yields steeply diminishing value and spreading across chambers and brood is more
// efficient.
export const GALLERIES = ["fortress", "chemical", "network"];

export const CHAMBERS = {
  palisade: { gallery: "fortress", depth: 1, effect: { armor: 2 } },
  moat: { gallery: "fortress", depth: 2, effect: { dr: 0.08 } },
  vault: { gallery: "fortress", depth: 3, effect: { tough: 15 } },
  formic: { gallery: "chemical", depth: 1, effect: { flat: 2 } },
  acid: { gallery: "chemical", depth: 2, effect: { pct: 0.02 } },
  spore: { gallery: "chemical", depth: 3, effect: { dot: 4 } },
  galleries: { gallery: "network", depth: 1, effect: { initiative: 2 } },
  broodcomb: { gallery: "network", depth: 2, effect: { strike: 0.1 } },
  warren: { gallery: "network", depth: 3, effect: { burst: 1 } },
};

export const CHAMBER_IDS = Object.keys(CHAMBERS);

export const GALLERY_DEPTH = {};
for (const [id, entry] of Object.entries(CHAMBERS)) {
  GALLERY_DEPTH[entry.gallery] = GALLERY_DEPTH[entry.gallery] || {};
  GALLERY_DEPTH[entry.gallery][entry.depth] = id;
}

export function chamberData(id) {
  const entry = CHAMBERS[id];
  if (!entry) throw new Error(`unknown chamber ${id}`);
  return entry;
}

export function chamberLevel(chambers, id) {
  return chambers[id] || 0;
}

// The gallery the colony has committed to, meaning any gallery carrying a level in
// a depth-two or depth-three chamber. Returns null when the colony has only
// depth-one dips.
export function specializedGallery(chambers) {
  for (const [id, entry] of Object.entries(CHAMBERS)) {
    if (entry.depth >= 2 && (chambers[id] || 0) > 0) return entry.gallery;
  }
  return null;
}

// The forage cost to dig a chamber by one level from its current level.
export function digCost(chambers, id) {
  return chamberLevel(chambers, id) + 1;
}

// Whether a single level may currently be added to a chamber, given prerequisites
// and the specialization lock-out. Returns { ok, reason }.
export function canDig(chambers, id) {
  const entry = chamberData(id);
  const gallery = entry.gallery;
  if (entry.depth === 1) return { ok: true, reason: null };
  const depth1 = GALLERY_DEPTH[gallery][1];
  const depth2 = GALLERY_DEPTH[gallery][2];
  if (entry.depth === 2 && chamberLevel(chambers, depth1) < 1) {
    return { ok: false, reason: `requires a level in ${depth1} first` };
  }
  if (entry.depth === 3 && chamberLevel(chambers, depth2) < 1) {
    return { ok: false, reason: `requires a level in ${depth2} first` };
  }
  const spec = specializedGallery(chambers);
  if (spec !== null && spec !== gallery) {
    return { ok: false, reason: `deep chambers sealed; colony is specialized into ${spec}` };
  }
  return { ok: true, reason: null };
}
