import { activeBonus } from "./data/traits.mjs";
import { unitData } from "./data/units.mjs";

// Each star level multiplies hp and attack by 1.8. Armor and speed do not scale
// with stars. Three identical one-star units merge into a two-star, and three
// two-stars merge into a three-star.
export const STAR_GROWTH = 1.8;
export const MAX_STAR = 3;

export function starMultiplier(star) {
  return STAR_GROWTH ** (Number(star) - 1);
}

// Sell refund for a owned unit: its tier cost multiplied by its star level. A
// one-star refunds its cost; a merged unit refunds proportionally more.
export function sellValue(cost, star) {
  return Number(cost) * Number(star);
}

// Base stat block for a unit at a given star, before synergy bonuses.
export function staredStats(id, star) {
  const entry = unitData(id);
  const mult = starMultiplier(star);
  return {
    hp: Math.round(entry.base.hp * mult),
    attack: Math.round(entry.base.attack * mult),
    armor: entry.base.armor,
    speed: entry.base.speed,
  };
}

// Count active synergies for a fielded set. Counts distinct unit ids per trait,
// then resolves each trait to its highest reached breakpoint. Returns a map from
// trait id to { count, threshold, bonus }.
export function computeSynergies(fielded) {
  const counts = {};
  for (const unit of fielded) {
    const entry = unitData(unit.id);
    for (const trait of [entry.origin, entry.class]) {
      counts[trait] = counts[trait] || new Set();
      counts[trait].add(unit.id);
    }
  }
  const active = {};
  for (const [trait, ids] of Object.entries(counts)) {
    const count = ids.size;
    const result = activeBonus(trait, count);
    if (result) active[trait] = { count, threshold: result.threshold, bonus: result.bonus };
    else active[trait] = { count, threshold: 0, bonus: null };
  }
  return active;
}

// Effective combat stats for one fielded unit: star-scaled base stats plus the
// flat bonuses from every active trait the unit holds.
export function effectiveStats(unit, synergies) {
  const entry = unitData(unit.id);
  const stats = staredStats(unit.id, unit.star);
  for (const trait of [entry.origin, entry.class]) {
    const active = synergies[trait];
    if (!active || !active.bonus) continue;
    for (const [stat, value] of Object.entries(active.bonus)) {
      stats[stat] += value;
    }
  }
  stats.hp = Math.max(1, stats.hp);
  stats.attack = Math.max(1, stats.attack);
  stats.armor = Math.max(0, stats.armor);
  stats.speed = Math.max(1, stats.speed);
  return stats;
}

// Damage one attack deals to a defender: attack minus the defender's armor,
// floored at 1 so a hit always chips some life.
export function attackDamage(attackerStats, defenderStats) {
  return Math.max(1, attackerStats.attack - defenderStats.armor);
}
