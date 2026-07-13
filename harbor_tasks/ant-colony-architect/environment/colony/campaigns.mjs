import { fixedIndex, fixedRoll } from "./random.mjs";

const TIERS = Object.freeze({
  trail: Object.freeze({
    tier: "trail",
    name: "Moss Trail Brood",
    raids: 12,
    round_cap: 10,
    start: Object.freeze({ foragers: 6, soldiers: 10, majors: 2 }),
    queen_max: 120,
    queen_regen: 40,
    start_forage: 6,
    start_food: 8,
    income: Object.freeze({ forage_base: 3, forage_k: 4, food_base: 4, food_per_major: 2 }),
    spoilage: 0.25,
    food_cap: 26,
    enemy: Object.freeze({
      hp_base: 105,
      hp_grow: 48,
      hp_var: 0.2,
      attack_base: 58,
      attack_grow: 25,
      attack_var: 0.2,
      armor_base: 4,
      armor_grow: 2,
      speed_base: 10,
      speed_grow: 0.7,
    }),
    score: Object.freeze({ raid_base: 100, raid_grow: 20 }),
    score_target: 2650,
  }),
  river: Object.freeze({
    tier: "river",
    name: "Riverbank Brood",
    raids: 16,
    round_cap: 10,
    start: Object.freeze({ foragers: 6, soldiers: 10, majors: 2 }),
    queen_max: 140,
    queen_regen: 44,
    start_forage: 6,
    start_food: 8,
    income: Object.freeze({ forage_base: 3, forage_k: 4, food_base: 4, food_per_major: 2 }),
    spoilage: 0.25,
    food_cap: 30,
    enemy: Object.freeze({
      hp_base: 125,
      hp_grow: 56,
      hp_var: 0.2,
      attack_base: 70,
      attack_grow: 30,
      attack_var: 0.2,
      armor_base: 5,
      armor_grow: 2.5,
      speed_base: 11,
      speed_grow: 0.8,
    }),
    score: Object.freeze({ raid_base: 120, raid_grow: 24 }),
    score_target: 4850,
  }),
});

export const ARCHETYPES = Object.freeze({
  beetle: Object.freeze({ hp: 1.3, attack: 1.35, armor: 1, speed: 0.8 }),
  swarm: Object.freeze({ hp: 0.8, attack: 1.2, armor: 0.35, speed: 1.5 }),
  termite: Object.freeze({ hp: 1.7, attack: 0.9, armor: 2.2, speed: 0.7 }),
});

const ARCHETYPE_IDS = Object.freeze(Object.keys(ARCHETYPES));

export function tierConfig(tier) {
  const config = TIERS[tier];
  if (!config) throw new Error(`unknown campaign tier ${tier}`);
  return structuredClone(config);
}

export function raidRoster(config, seed) {
  return Array.from({ length: config.raids }, (_, index) => {
    const archetype = ARCHETYPE_IDS[fixedIndex(ARCHETYPE_IDS.length, seed, index, 7)];
    const multiplier = ARCHETYPES[archetype];
    const hpVariance = 1 + (fixedRoll(seed, index, 13) - 0.5) * config.enemy.hp_var;
    const attackVariance = 1 + (fixedRoll(seed, index, 17) - 0.5) * config.enemy.attack_var;
    return {
      index,
      archetype,
      hp: Math.round(
        (config.enemy.hp_base + config.enemy.hp_grow * index) * multiplier.hp * hpVariance,
      ),
      attack: Math.round(
        (config.enemy.attack_base + config.enemy.attack_grow * index) *
          multiplier.attack *
          attackVariance,
      ),
      armor: Math.round(
        (config.enemy.armor_base + config.enemy.armor_grow * index) * multiplier.armor,
      ),
      speed: Math.round(
        (config.enemy.speed_base + config.enemy.speed_grow * index) * multiplier.speed,
      ),
    };
  });
}
