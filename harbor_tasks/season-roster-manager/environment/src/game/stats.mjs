import { activeBonus, styleMultiplier } from "./data/chemistry.mjs";
import { playerData } from "./data/players.mjs";

export const RANK_GROWTH = 1.8;
export const MAX_RANK = 3;

export function rankMultiplier(rank) {
  return RANK_GROWTH ** (Number(rank) - 1);
}

export function releaseValue(salary, rank) {
  return Number(salary) * Number(rank);
}

export function rankedStats(id, rank) {
  const entry = playerData(id);
  const mult = rankMultiplier(rank);
  return {
    hp: Math.round(entry.base.hp * mult),
    attack: Math.round(entry.base.attack * mult),
    armor: entry.base.armor,
    speed: entry.base.speed,
  };
}

export function rosterSalary(roster) {
  return roster.reduce((sum, player) => sum + playerData(player.id).salary, 0);
}

export function computeChemistry(starters) {
  const counts = {};
  for (const player of starters) {
    const entry = playerData(player.id);
    for (const tag of [entry.conference, entry.position]) {
      counts[tag] = counts[tag] || new Set();
      counts[tag].add(player.id);
    }
  }
  const active = {};
  for (const [tag, ids] of Object.entries(counts)) {
    const count = ids.size;
    const result = activeBonus(tag, count);
    if (result) active[tag] = { count, threshold: result.threshold, bonus: result.bonus };
    else active[tag] = { count, threshold: 0, bonus: null };
  }
  return active;
}

export function fatigueFactor(fatigue) {
  const clamped = Math.max(0, Math.min(100, Number(fatigue) || 0));
  return 1 - clamped / 220;
}

export function moraleFactor(streak) {
  const magnitude = Math.abs(Number(streak) || 0);
  if (streak > 0) return 1 + Math.min(0.18, magnitude * 0.03);
  if (streak < 0) return 1 - Math.min(0.12, magnitude * 0.02);
  return 1.0;
}

export function effectiveStats(player, chemistry, opponentDominantStyle, morale) {
  const entry = playerData(player.id);
  const stats = rankedStats(player.id, player.rank);
  for (const tag of [entry.conference, entry.position]) {
    const active = chemistry[tag];
    if (!active || !active.bonus) continue;
    for (const [stat, value] of Object.entries(active.bonus)) {
      stats[stat] += value;
    }
  }
  const fatigue = fatigueFactor(player.fatigue);
  const style = styleMultiplier(entry.style, opponentDominantStyle);
  stats.attack = Math.max(1, Math.round(stats.attack * fatigue * style * morale));
  stats.speed = Math.max(1, Math.round(stats.speed * fatigue));
  stats.hp = Math.max(1, Math.round(stats.hp * fatigue));
  stats.armor = Math.max(0, stats.armor);
  return stats;
}

export function possessionDamage(attackerStats, defenderStats) {
  return Math.max(1, attackerStats.attack - defenderStats.armor);
}
