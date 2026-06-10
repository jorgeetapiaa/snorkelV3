import { shuffle } from "../util/rng.mjs";

export const MAX_ABILITY_LEVEL = 5;

// Per-wave stat-boost magnitude: +max(1, round(wave / 5)).
export function statBoostAmount(wave) {
  return Math.max(1, Math.round(wave / 5));
}

// Catalog of every augment option the arena can offer.
// id values are stable identifiers used by the offer draw and the apply step.
export const AUGMENT_CATALOG = [
  { id: "stat_health", kind: "stat", stat: "health", label: "Vitality" },
  { id: "stat_dmg", kind: "stat", stat: "dmg", label: "Sharpened Rounds" },
  { id: "stat_aps", kind: "stat", stat: "aps", label: "Rapid Fire" },
  { id: "stat_range", kind: "stat", stat: "range", label: "Long Sight" },
  { id: "flat_range", kind: "flat_range", label: "Scope" },
  { id: "poison", kind: "ability", ability: "poison", label: "Poison Aura" },
  { id: "regen", kind: "ability", ability: "regen", label: "Regeneration" },
  { id: "multishot", kind: "ability", ability: "multishot", label: "Multishot" },
  { id: "frost", kind: "ability", ability: "frost", label: "Frost Field" },
  { id: "lifesteal", kind: "ability", ability: "lifesteal", label: "Lifesteal" },
];

const CATALOG_BY_ID = new Map(AUGMENT_CATALOG.map((entry) => [entry.id, entry]));

export function augmentById(id) {
  return CATALOG_BY_ID.get(id) || null;
}

// Three distinct augment options drawn deterministically from the catalog for a
// given seed and wave. Independent of player state so offers are reproducible.
export function offersFor(seed, wave) {
  const draw = shuffle(
    AUGMENT_CATALOG.map((entry) => entry.id),
    (Number(seed) * 1000003 + wave * 97 + 13) >>> 0,
  );
  return draw.slice(0, 3);
}

// Poison aura: base damage equals the level and base radius equals level + 1.
// At max level both are doubled relative to that level's natural value.
export function poisonStats(level) {
  if (level <= 0) return { dmg: 0, radius: 0 };
  if (level >= MAX_ABILITY_LEVEL) {
    return { dmg: level * 2, radius: (level + 1) * 2 };
  }
  return { dmg: level, radius: level + 1 };
}

// Regeneration heals this many hit points per second, doubled at max level.
export function regenPerSecond(level) {
  if (level <= 0) return 0;
  return level >= MAX_ABILITY_LEVEL ? level * 2 : level;
}

// Multishot lets each player attack strike this many extra enemies, doubled at max.
export function multishotExtraTargets(level) {
  if (level <= 0) return 0;
  return level >= MAX_ABILITY_LEVEL ? level * 2 : level;
}

// Lifesteal heals this many hit points per kill, doubled at max level.
export function lifestealPerKill(level) {
  if (level <= 0) return 0;
  return level >= MAX_ABILITY_LEVEL ? level * 2 : level;
}

// Frost field: enemies inside the radius move at a reduced fraction of their
// speed. Slow strength grows with level (doubled at max) and is capped so
// enemies never fully stop.
export function frostStats(level) {
  if (level <= 0) return { radius: 0, slow: 0 };
  const rawSlow = level >= MAX_ABILITY_LEVEL ? level * 2 * 0.1 : level * 0.1;
  return { radius: 2 + level, slow: Math.min(0.8, rawSlow) };
}

// Apply one chosen augment option to the mutable player state for the given wave.
export function applyAugment(player, optionId, wave) {
  const entry = augmentById(optionId);
  if (!entry) throw new Error(`unknown augment option ${optionId}`);
  if (entry.kind === "stat") {
    const amount = statBoostAmount(wave);
    if (entry.stat === "health") {
      player.bonus_max_hp += amount;
      player.hp += amount;
    } else if (entry.stat === "dmg") {
      player.bonus_dmg += amount;
    } else if (entry.stat === "aps") {
      player.bonus_aps += amount;
    } else if (entry.stat === "range") {
      player.bonus_range += amount;
    }
  } else if (entry.kind === "flat_range") {
    player.bonus_range += 1;
  } else if (entry.kind === "ability") {
    player.abilities[entry.ability] = Math.min(
      MAX_ABILITY_LEVEL,
      player.abilities[entry.ability] + 1,
    );
  }
  return player;
}
