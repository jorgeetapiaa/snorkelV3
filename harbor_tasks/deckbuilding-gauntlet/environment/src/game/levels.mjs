import { clone } from "../util/clone.mjs";

// Shared run economy. base_energy is refilled at the start of every player turn,
// hand_size cards are drawn each turn, and start_hp is the life pool the run
// carries across the whole gauntlet. turn_cap ends a fight that stalls too long.
const ECONOMY = {
  start_hp: 75,
  hand_size: 5,
  base_energy: 3,
  turn_cap: 40,
};

const LEVELS = {
  1: {
    level: 1,
    name: "Frost Warrens",
    fights: 12,
    heal_between: 16,
    enemy: { hp_start: 16, hp_step: 3, atk_start: 7, atk_step: 0.8, buff_strength: 2 },
    offer: { rare_weight: 0.1, rare_weight_step: 0.012, rare_weight_cap: 0.25, uncommon_weight: 0.32 },
    scoring: { win_points: 55, fight_points: 14, hp_bonus: 7, win_bonus: 28 },
    minimum_score: 2000,
  },
  2: {
    level: 2,
    name: "Molten Spire",
    fights: 16,
    heal_between: 21,
    enemy: { hp_start: 16, hp_step: 2.5, atk_start: 7, atk_step: 0.55, buff_strength: 2 },
    offer: { rare_weight: 0.12, rare_weight_step: 0.015, rare_weight_cap: 0.3, uncommon_weight: 0.34 },
    scoring: { win_points: 60, fight_points: 16, hp_bonus: 8, win_bonus: 30 },
    minimum_score: 3400,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Deckbuilding Gauntlet level ${level}`);
  return clone({ ...ECONOMY, ...base });
}
