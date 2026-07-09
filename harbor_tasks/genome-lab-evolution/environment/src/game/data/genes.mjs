// Gene tree. Edits are organised into three lineages, each a path of three tiers.
// A tier-two gene requires at least one level in its lineage's tier-one gene, and a
// tier-three gene requires its lineage's tier-two gene. The tree is gated by a
// dominant-trait lock-out: the moment the culture takes any level in a tier-two or
// tier-three gene, that lineage becomes its specialization and the deeper genes of
// the other two lineages lock for the rest of the run. Every lineage's tier-one
// gene stays available, but shallow genes outside the specialization only express at
// half strength once a deep commitment is made.
//
// Raising a gene costs more for each level already held: taking a gene from level L
// to level L+1 costs L+1 research points, so pouring points into a single gene
// yields steeply diminishing value and spreading across genes and roles is more
// efficient. Tier-three genes also carry documented trade-offs that weaken other
// combat stats as they level up.
export const LINEAGES = ["thermophile", "predator", "pathogen"];

export const GENES = {
  thermoadapt: { lineage: "thermophile", tier: 1, effect: { armor: 2 } },
  chaperone: { lineage: "thermophile", tier: 2, effect: { dr: 0.08 } },
  extremozyme: { lineage: "thermophile", tier: 3, effect: { tough: 15 }, tradeoff: { initiative: 1 } },
  keratin: { lineage: "predator", tier: 1, effect: { armor: 2 } },
  reflex: { lineage: "predator", tier: 2, effect: { dr: 0.08 } },
  spines: { lineage: "predator", tier: 3, effect: { tough: 15 }, tradeoff: { pct: 0.01 } },
  antigens: { lineage: "pathogen", tier: 1, effect: { flat: 2 } },
  antibodies: { lineage: "pathogen", tier: 2, effect: { pct: 0.02 } },
  sterilize: { lineage: "pathogen", tier: 3, effect: { dot: 4 }, tradeoff: { armor: 1 } },
};

export const GENE_IDS = Object.keys(GENES);

export const LINEAGE_TIER = {};
for (const [id, entry] of Object.entries(GENES)) {
  LINEAGE_TIER[entry.lineage] = LINEAGE_TIER[entry.lineage] || {};
  LINEAGE_TIER[entry.lineage][entry.tier] = id;
}

export function geneData(id) {
  const entry = GENES[id];
  if (!entry) throw new Error(`unknown gene ${id}`);
  return entry;
}

export function geneLevel(genes, id) {
  return genes[id] || 0;
}

export function specializedLineage(genes) {
  for (const [id, entry] of Object.entries(GENES)) {
    if (entry.tier >= 2 && (genes[id] || 0) > 0) return entry.lineage;
  }
  return null;
}

export function spliceCost(genes, id) {
  return geneLevel(genes, id) + 1;
}

export function canSplice(genes, id) {
  const entry = geneData(id);
  const lineage = entry.lineage;
  if (entry.tier === 1) return { ok: true, reason: null };
  const tier1 = LINEAGE_TIER[lineage][1];
  const tier2 = LINEAGE_TIER[lineage][2];
  if (entry.tier === 2 && geneLevel(genes, tier1) < 1) {
    return { ok: false, reason: `requires a level in ${tier1} first` };
  }
  if (entry.tier === 3 && geneLevel(genes, tier2) < 1) {
    return { ok: false, reason: `requires a level in ${tier2} first` };
  }
  const spec = specializedLineage(genes);
  if (spec !== null && spec !== lineage) {
    return { ok: false, reason: `deep genes locked; culture is specialized into ${spec}` };
  }
  return { ok: true, reason: null };
}

// Effective gene level after dominant-trait lock-out and shallow off-lineage penalty.
export function expressedLevel(genes, id) {
  const entry = geneData(id);
  const raw = geneLevel(genes, id);
  if (raw <= 0) return 0;
  const spec = specializedLineage(genes);
  if (spec === null || spec === entry.lineage) return raw;
  if (entry.tier === 1) return Math.floor(raw * 0.5);
  return 0;
}
