import { AURA_ROUNDS, STATUS, lookupReaction } from "./data/elements.mjs";
import { compileSpell } from "./forge.mjs";

// A duel is a deterministic function of the mage's carried stats, the challenger
// profile, and the forged spellbook. Nothing is random once the challenger is
// generated, so the same book against the same challenger always plays out the
// same way and a planner can search spellbooks by simulating them locally.

function freshChallengerState(challenger) {
  return {
    hp: challenger.max_hp,
    armor: challenger.armor,
    speed: challenger.speed,
    resist: { ...challenger.resist },
    atk_power: challenger.atk_power,
    atk_cooldown: challenger.atk_cooldown,
    atk_cd_remaining: 0,
    aura: null,
    status: {
      burn: { rounds: 0, dmg: 0 },
      chill: { rounds: 0 },
      shock: { rounds: 0 },
    },
  };
}

function applyStatus(target, status, hitDamage) {
  if (!status) return;
  if (status.kind === "burn") {
    const dmg = Math.max(1, Math.floor(STATUS.burn.tick_fraction * hitDamage));
    target.status.burn = {
      rounds: Math.max(target.status.burn.rounds, status.rounds),
      dmg: Math.max(target.status.burn.dmg, dmg),
    };
    return;
  }
  if (status.kind === "chill") {
    target.status.chill.rounds = Math.max(target.status.chill.rounds, status.rounds);
    return;
  }
  if (status.kind === "shock") {
    target.status.shock.rounds = Math.max(target.status.shock.rounds, status.rounds);
  }
}

function resolveStrike(spell, target) {
  let dmg = spell.per_strike_power;
  if (spell.element !== "force") {
    let mult = target.resist[spell.element];
    if (spell.pierce) mult = mult + (1 - mult) * 0.5;
    dmg *= mult;
  }
  const armor = spell.pierce ? 0 : target.armor;
  dmg = Math.max(1, dmg - armor);

  let reaction = null;
  if (spell.element !== "force" && target.aura && target.aura.rounds > 0) {
    reaction = lookupReaction(target.aura.element, spell.element);
  }
  if (reaction) dmg *= reaction.burst;
  if (target.status.shock.rounds > 0) dmg *= 1 + STATUS.shock.damage_bonus;

  dmg = Math.floor(dmg);
  target.hp -= dmg;

  if (reaction) {
    target.aura = null;
    if (reaction.status) applyStatus(target, reaction.status, dmg);
  } else if (spell.element !== "force") {
    target.aura = { element: spell.element, rounds: AURA_ROUNDS };
  }
  if (spell.kindle_status) applyStatus(target, spell.kindle_status, dmg);
  return dmg;
}

function upkeep(target, mage, cooldowns, cfg) {
  if (target.status.burn.rounds > 0) target.hp -= target.status.burn.dmg;
  target.status.burn.rounds = Math.max(0, target.status.burn.rounds - 1);
  target.status.chill.rounds = Math.max(0, target.status.chill.rounds - 1);
  target.status.shock.rounds = Math.max(0, target.status.shock.rounds - 1);
  if (target.aura) {
    target.aura.rounds -= 1;
    if (target.aura.rounds <= 0) target.aura = null;
  }
  for (let i = 0; i < cooldowns.length; i += 1) cooldowns[i] = Math.max(0, cooldowns[i] - 1);
  target.atk_cd_remaining = Math.max(0, target.atk_cd_remaining - 1);
  mage.mana = Math.min(cfg.mage.mana_max, mage.mana + cfg.mage.mana_regen);
}

function mageTurn(spells, cooldowns, mage, target, cfg) {
  let idx = -1;
  for (let i = 0; i < spells.length; i += 1) {
    if (cooldowns[i] === 0) {
      idx = i;
      break;
    }
  }
  if (idx === -1) {
    mage.mana = Math.min(cfg.mage.mana_max, mage.mana + cfg.mage.mana_regen);
    return;
  }
  const spell = spells[idx];
  if (spell.mana > mage.mana) {
    mage.mana = Math.min(cfg.mage.mana_max, mage.mana + cfg.mage.mana_regen);
    return;
  }
  mage.mana -= spell.mana;
  cooldowns[idx] = spell.cooldown;
  for (let s = 0; s < spell.strikes; s += 1) {
    resolveStrike(spell, target);
    if (target.hp <= 0) break;
  }
}

function challengerTurn(mage, target) {
  if (target.atk_cd_remaining > 0) return;
  const dmg = Math.max(1, target.atk_power - mage.armor);
  mage.hp -= dmg;
  target.atk_cd_remaining = target.atk_cooldown;
}

// Simulate one duel. mageHp is the mage's current health entering the bout. Returns
// the outcome, the mage's health afterward (clamped at zero on a loss), and how
// many rounds it took.
export function simulateDuel(mageHp, challenger, book, cfg) {
  const spells = book.map(compileSpell);
  const cooldowns = spells.map(() => 0);
  const mage = { hp: mageHp, mana: cfg.mage.mana_max, armor: cfg.mage.armor };
  const target = freshChallengerState(challenger);

  for (let round = 1; round <= cfg.round_cap; round += 1) {
    upkeep(target, mage, cooldowns, cfg);
    if (target.hp <= 0) {
      return { win: true, mage_hp: Math.max(0, Math.floor(mage.hp)), rounds: round };
    }
    const chillActive = target.status.chill.rounds > 0;
    const effSpeed = target.speed - (chillActive ? STATUS.chill.speed_penalty : 0);
    const mageFirst = cfg.mage.speed >= effSpeed;

    const order = mageFirst
      ? [() => mageTurn(spells, cooldowns, mage, target, cfg), () => challengerTurn(mage, target)]
      : [() => challengerTurn(mage, target), () => mageTurn(spells, cooldowns, mage, target, cfg)];

    for (const act of order) {
      act();
      if (target.hp <= 0) {
        return { win: true, mage_hp: Math.max(0, Math.floor(mage.hp)), rounds: round };
      }
      if (mage.hp <= 0) {
        return { win: false, mage_hp: 0, rounds: round };
      }
    }
  }
  return { win: false, mage_hp: Math.max(0, Math.floor(mage.hp)), rounds: cfg.round_cap, timeout: true };
}
