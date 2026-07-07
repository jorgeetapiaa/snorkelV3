// Trait tree. Mutations are organised into three branches, each a path of three
// tiers. A tier-two trait requires at least one level in its branch's tier-one
// trait, and a tier-three trait requires its branch's tier-two trait. The tree is
// gated by a specialization lock-out: the moment the swarm takes any level in a
// tier-two or tier-three trait, that branch becomes its specialization and the
// deeper tiers of the other two branches are locked for the rest of the run. Every
// branch's tier-one trait stays available, so a hive can dip shallowly into all
// three paths but can only go deep down one.
//
// Raising a trait costs more for each level already held: taking a trait from
// level L to level L+1 costs L+1 mutation points, so pouring points into a single
// trait yields steeply diminishing value and spreading across traits and castes is
// more efficient.
export const BRANCHES = ["carapace", "venom", "speed"];

export const TRAITS = {
  chitin: { branch: "carapace", tier: 1, effect: { armor: 2 } },
  plating: { branch: "carapace", tier: 2, effect: { dr: 0.08 } },
  bulwark: { branch: "carapace", tier: 3, effect: { tough: 15 } },
  toxin: { branch: "venom", tier: 1, effect: { flat: 2 } },
  corrosion: { branch: "venom", tier: 2, effect: { pct: 0.02 } },
  plague: { branch: "venom", tier: 3, effect: { dot: 4 } },
  sprint: { branch: "speed", tier: 1, effect: { initiative: 2 } },
  frenzy: { branch: "speed", tier: 2, effect: { strike: 0.1 } },
  blitz: { branch: "speed", tier: 3, effect: { blitz: 1 } },
};

export const TRAIT_IDS = Object.keys(TRAITS);

export const BRANCH_TIER = {};
for (const [id, entry] of Object.entries(TRAITS)) {
  BRANCH_TIER[entry.branch] = BRANCH_TIER[entry.branch] || {};
  BRANCH_TIER[entry.branch][entry.tier] = id;
}

export function traitData(id) {
  const entry = TRAITS[id];
  if (!entry) throw new Error(`unknown trait ${id}`);
  return entry;
}

export function traitLevel(traits, id) {
  return traits[id] || 0;
}

// The branch the swarm has committed to, meaning any branch carrying a level in a
// tier-two or tier-three trait. Returns null when the hive has only tier-one dips.
export function specializedBranch(traits) {
  for (const [id, entry] of Object.entries(TRAITS)) {
    if (entry.tier >= 2 && (traits[id] || 0) > 0) return entry.branch;
  }
  return null;
}

// The mutation-point cost to raise a trait by one level from its current level.
export function raiseCost(traits, id) {
  return traitLevel(traits, id) + 1;
}

// Whether a single level may currently be added to a trait, given prerequisites
// and the specialization lock-out. Returns { ok, reason }.
export function canRaise(traits, id) {
  const entry = traitData(id);
  const branch = entry.branch;
  if (entry.tier === 1) return { ok: true, reason: null };
  const tier1 = BRANCH_TIER[branch][1];
  const tier2 = BRANCH_TIER[branch][2];
  if (entry.tier === 2 && traitLevel(traits, tier1) < 1) {
    return { ok: false, reason: `requires a level in ${tier1} first` };
  }
  if (entry.tier === 3 && traitLevel(traits, tier2) < 1) {
    return { ok: false, reason: `requires a level in ${tier2} first` };
  }
  const spec = specializedBranch(traits);
  if (spec !== null && spec !== branch) {
    return { ok: false, reason: `deep tiers locked; hive is specialized into ${spec}` };
  }
  return { ok: true, reason: null };
}
