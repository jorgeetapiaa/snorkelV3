import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the platoon the player commands, the
// number of enemies in the gauntlet, how much health tanks repair and how much
// ammunition is resupplied between engagements, the per-engagement turn cap, the
// enemy scaling, the score weights, and the score bar. The enemy gauntlet is drawn
// deterministically from the run seed and the engagement index (see
// data/enemies.mjs), so each seed is a different but fully reproducible skirmish.
const LEVELS = {
  1: {
    level: 1,
    name: "Ridgeline Picket",
    platoon: ["medium", "heavy", "scout"],
    engagements: 8,
    repair_fraction: 0.35,
    resupply: { ap: 4, he: 2, smoke: 1 },
    turn_cap: 40,
    enemy: { growth: 0.065, tough: 1.12, bounty_base: 120, bounty_grow: 20 },
    score: { hp_weight: 1 },
    minimum_score: 1600,
  },
  2: {
    level: 2,
    name: "The Broken Front",
    platoon: ["medium", "heavy", "scout", "medium"],
    engagements: 11,
    repair_fraction: 0.38,
    resupply: { ap: 4, he: 2, smoke: 1 },
    turn_cap: 40,
    enemy: { growth: 0.06, tough: 1.12, bounty_base: 140, bounty_grow: 24 },
    score: { hp_weight: 1 },
    minimum_score: 2900,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Tank Platoon level ${level}`);
  return clone(base);
}
