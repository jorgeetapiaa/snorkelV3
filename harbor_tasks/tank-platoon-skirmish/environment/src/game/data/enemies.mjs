import { rollInt } from "../../util/rng.mjs";

// Enemy archetypes. Each opponent in the gauntlet is one of these, drawn
// deterministically from the seed and its position. Front armor is the plate you
// face head-on; side armor is far thinner and only reachable by flanking. Light
// tanks fold to any gun, mediums have a tough face but a soft flank, heavies shrug
// off frontal AP unless the shot comes from a heavy gun or the side, and infantry
// have almost no armor but hide well, so they are best answered with high explosive
// after being spotted.
export const ARCHETYPES = {
  light: {
    hp: 70,
    front_armor: 50,
    side_armor: 34,
    turret_armor: 55,
    gun_pen: 88,
    ap_damage: 32,
    he_damage: 18,
    accuracy: 0.62,
    fire_cooldown: 1,
    concealment: 0.2,
    soft: false,
  },
  medium: {
    hp: 115,
    front_armor: 95,
    side_armor: 55,
    turret_armor: 105,
    gun_pen: 122,
    ap_damage: 48,
    he_damage: 22,
    accuracy: 0.65,
    fire_cooldown: 1,
    concealment: 0.15,
    soft: false,
  },
  heavy: {
    hp: 175,
    front_armor: 150,
    side_armor: 80,
    turret_armor: 175,
    gun_pen: 150,
    ap_damage: 78,
    he_damage: 26,
    accuracy: 0.66,
    fire_cooldown: 2,
    concealment: 0.1,
    soft: false,
  },
  infantry: {
    hp: 55,
    front_armor: 6,
    side_armor: 6,
    turret_armor: 6,
    gun_pen: 70,
    ap_damage: 24,
    he_damage: 0,
    accuracy: 0.55,
    fire_cooldown: 1,
    concealment: 0.5,
    soft: true,
  },
};

export const ARCHETYPE_IDS = Object.keys(ARCHETYPES);

const KIND_ARCH = 5;

export function generateEnemy(cfg, seed, index) {
  const s = Number(seed);
  const archetype = ARCHETYPE_IDS[rollInt(ARCHETYPE_IDS.length, s, index, KIND_ARCH)];
  const base = ARCHETYPES[archetype];
  const tough = cfg.enemy.tough;
  // Health climbs with the growth rate, while armor, penetration, and damage climb
  // more slowly, so late enemies are beefier without becoming impenetrable or
  // one-shotting the platoon.
  const gHp = 1 + cfg.enemy.growth * index;
  const gArmor = 1 + cfg.enemy.growth * 0.55 * index;
  const gDmg = 1 + cfg.enemy.growth * 0.5 * index;
  const hp = Math.round(base.hp * gHp * tough);
  return {
    index,
    archetype,
    soft: base.soft,
    hp,
    max_hp: hp,
    front_armor: Math.round(base.front_armor * gArmor * tough),
    side_armor: Math.round(base.side_armor * gArmor * tough),
    turret_armor: Math.round(base.turret_armor * gArmor * tough),
    gun_pen: Math.round(base.gun_pen * gArmor * tough),
    ap_damage: Math.round(base.ap_damage * gDmg * tough),
    he_damage: Math.round(base.he_damage * gDmg),
    accuracy: Math.min(0.9, base.accuracy + 0.01 * index),
    fire_cooldown: base.fire_cooldown,
    concealment: base.concealment,
    bounty: cfg.enemy.bounty_base + cfg.enemy.bounty_grow * index,
  };
}
