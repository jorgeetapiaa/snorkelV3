import { roll, rollInt } from "../../util/rng.mjs";

// Enemy raids. Each raid is one of three archetypes, drawn deterministically from
// the seed and the raid index. A beetle raid is a small number of powerful
// attackers with heavy hitting power. A swarm raid is a fast rush that chips the
// colony down quickly. A termite raid is a slow mass of heavily plated bulk with a
// large health pool and high armor that shrugs off flat damage. A raid is
// described in aggregate by its total health, the damage it deals to the colony
// each round, the armor that blunts the colony's flat damage, and its speed, which
// decides who strikes first.
export const ARCHETYPES = {
  beetle: { hp: 1.3, attack: 1.35, armor: 1.0, speed: 0.8 },
  swarm: { hp: 0.8, attack: 1.2, armor: 0.35, speed: 1.5 },
  termite: { hp: 1.7, attack: 0.9, armor: 2.2, speed: 0.7 },
};

export const ARCHETYPE_IDS = Object.keys(ARCHETYPES);

const KIND_ARCH = 7;
const KIND_HPVAR = 13;
const KIND_ATKVAR = 17;

export function generateRaid(cfg, seed, index) {
  const s = Number(seed);
  const archetype = ARCHETYPE_IDS[rollInt(ARCHETYPE_IDS.length, s, index, KIND_ARCH)];
  const mult = ARCHETYPES[archetype];
  const hpVar = 1 + (roll(s, index, KIND_HPVAR) - 0.5) * cfg.enemy.hp_var;
  const atkVar = 1 + (roll(s, index, KIND_ATKVAR) - 0.5) * cfg.enemy.atk_var;
  const hp = Math.round((cfg.enemy.hp_base + cfg.enemy.hp_grow * index) * mult.hp * hpVar);
  const attack = Math.round((cfg.enemy.atk_base + cfg.enemy.atk_grow * index) * mult.attack * atkVar);
  const armor = Math.round((cfg.enemy.armor_base + cfg.enemy.armor_grow * index) * mult.armor);
  const speed = Math.round((cfg.enemy.speed_base + cfg.enemy.speed_grow * index) * mult.speed);
  return { index, archetype, hp, attack, armor, speed };
}
