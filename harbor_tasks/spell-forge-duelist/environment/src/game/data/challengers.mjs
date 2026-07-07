import { roll, rollInt } from "../../util/rng.mjs";
import { REACTIVE_ELEMENTS } from "./elements.mjs";

// Challenger roster flavour names, cycled by bout index. Names are cosmetic; the
// stats below are what matter in a duel.
const NAMES = [
  "Cinderling",
  "Hoarfrost Adept",
  "Stormcaller",
  "Ashen Knight",
  "Rimeguard",
  "Voltaic Seer",
  "Emberwarden",
  "Glacial Revenant",
  "Tempest Marshal",
  "Pyre Archon",
  "Frostbound Tyrant",
  "Thunder Sovereign",
];

const KIND_WEAK = 11;
const KIND_RESIST = 13;
const KIND_AFFINITY = 17;
const KIND_HPVAR = 19;
const KIND_SPEEDVAR = 23;

// The multipliers applied to incoming damage of each element. A challenger is weak
// to one reactive element (takes extra) and resistant to another (takes less);
// the third is neutral. force damage always ignores these multipliers.
const WEAK_MULT = 1.5;
const RESIST_MULT = 0.5;

// Build the deterministic profile of the challenger at a given bout index for a
// level and seed. Every attribute is keyed to the seed and index, so the same
// bout on the same seed always yields the same opponent and a planner can foresee
// the whole gauntlet.
export function generateChallenger(cfg, seed, index) {
  const s = Number(seed);
  const weakIdx = rollInt(REACTIVE_ELEMENTS.length, s, index, KIND_WEAK);
  let resistIdx = rollInt(REACTIVE_ELEMENTS.length, s, index, KIND_RESIST);
  if (resistIdx === weakIdx) resistIdx = (resistIdx + 1) % REACTIVE_ELEMENTS.length;
  const weakness = REACTIVE_ELEMENTS[weakIdx];
  const resistance = REACTIVE_ELEMENTS[resistIdx];

  const resist = {};
  for (const el of REACTIVE_ELEMENTS) resist[el] = 1.0;
  resist[weakness] = WEAK_MULT;
  resist[resistance] = RESIST_MULT;

  const hpVar = 1 + (roll(s, index, KIND_HPVAR) - 0.5) * cfg.challenger.hp_var;
  const hp = Math.round((cfg.challenger.hp_base + cfg.challenger.hp_grow * index) * hpVar);
  const armor = Math.round(cfg.challenger.armor_base + cfg.challenger.armor_grow * index);
  const speedVar = rollInt(cfg.challenger.speed_var + 1, s, index, KIND_SPEEDVAR);
  const speed = cfg.challenger.speed_base + speedVar;
  const atkPower = Math.round(cfg.challenger.atk_base + cfg.challenger.atk_grow * index);
  const affinity = REACTIVE_ELEMENTS[rollInt(REACTIVE_ELEMENTS.length, s, index, KIND_AFFINITY)];
  const bounty = cfg.challenger.bounty_base + cfg.challenger.bounty_grow * index;

  return {
    index,
    name: NAMES[index % NAMES.length],
    hp,
    max_hp: hp,
    armor,
    speed,
    resist,
    weakness,
    resistance,
    atk_element: affinity,
    atk_power: atkPower,
    atk_cooldown: cfg.challenger.atk_cooldown,
    bounty,
  };
}
