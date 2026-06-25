import { towerData } from "./data/towers.mjs";

// Fraction of total gold invested in a tower that is returned when it is sold.
export const SELL_REFUND = 0.7;

// Effective combat stats for a tower at a given upgrade level (1-based). Damage
// scales geometrically per level; range and splash gain the per-level additions;
// cooldown and slow are fixed by the tower type.
export function towerStats(type, level) {
  const entry = towerData(type);
  const steps = Number(level) - 1;
  return {
    damage: Math.round(entry.base.damage * entry.upgrade.damage_mult ** steps),
    range: entry.base.range + entry.upgrade.range_add * steps,
    cooldown: entry.base.cooldown,
    splash: entry.base.splash + entry.upgrade.splash_add * steps,
    slow: entry.base.slow,
    slow_ticks: entry.base.slow_ticks,
    damage_type: entry.damage_type,
  };
}

export function buildCost(type) {
  return towerData(type).cost;
}

// Gold to upgrade a tower from its current level to the next.
export function upgradeCost(type, currentLevel) {
  return Math.round(towerData(type).cost * (0.8 + 0.4 * Number(currentLevel)));
}

export function sellValue(invested) {
  return Math.floor(Number(invested) * SELL_REFUND);
}

// Hit points for a creep at a wave-scaled multiplier.
export function scaledHp(baseHp, multiplier) {
  return Math.round(Number(baseHp) * Number(multiplier));
}
