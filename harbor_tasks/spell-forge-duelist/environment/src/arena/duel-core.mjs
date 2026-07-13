import { REACTIONS, STATUS_RULES } from "./rune-catalog.mjs";
import { compileSpell } from "./spellbook.mjs";

function freshTarget(challenger) {
  return {
    hp: challenger.hp,
    armor: challenger.armor,
    speed: challenger.speed,
    resist: { ...challenger.resist },
    attack_power: challenger.attack_power,
    attack_cooldown: challenger.attack_cooldown,
    attack_wait: 0,
    aura: null,
    burn: { rounds: 0, damage: 0 },
    chill_rounds: 0,
    shock_rounds: 0,
  };
}

function applyStatus(target, status, hitDamage) {
  if (!status) return;
  if (status.kind === "burn") {
    target.burn.rounds = Math.max(target.burn.rounds, status.rounds);
    target.burn.damage = Math.max(
      target.burn.damage,
      Math.max(1, Math.floor(STATUS_RULES.burn_tick_fraction * hitDamage)),
    );
  } else if (status.kind === "chill") {
    target.chill_rounds = Math.max(target.chill_rounds, status.rounds);
  } else if (status.kind === "shock") {
    target.shock_rounds = Math.max(target.shock_rounds, status.rounds);
  }
}

function reactionFor(aura, incoming) {
  if (!aura || aura === incoming || aura === "force" || incoming === "force") return null;
  return REACTIONS[[aura, incoming].sort().join("+")] ?? null;
}

function strike(spell, target) {
  let damage = spell.per_strike_power;
  if (spell.element !== "force") {
    let multiplier = target.resist[spell.element];
    if (spell.pierce) multiplier += (1 - multiplier) * 0.5;
    damage *= multiplier;
  }
  damage = Math.max(1, damage - (spell.pierce ? 0 : target.armor));

  const reaction = reactionFor(target.aura?.element, spell.element);
  if (reaction) damage *= reaction.burst;
  if (target.shock_rounds > 0) damage *= 1 + STATUS_RULES.shock_damage_bonus;
  damage = Math.floor(damage);
  target.hp -= damage;

  if (reaction) {
    target.aura = null;
    applyStatus(target, reaction.status, damage);
  } else if (spell.element !== "force") {
    target.aura = { element: spell.element, rounds: STATUS_RULES.aura_rounds };
  }
  applyStatus(target, spell.kindle_status, damage);
}

function upkeep(target, mage, cooldowns, scenario) {
  if (target.burn.rounds > 0) target.hp -= target.burn.damage;
  target.burn.rounds = Math.max(0, target.burn.rounds - 1);
  target.chill_rounds = Math.max(0, target.chill_rounds - 1);
  target.shock_rounds = Math.max(0, target.shock_rounds - 1);
  if (target.aura) {
    target.aura.rounds -= 1;
    if (target.aura.rounds <= 0) target.aura = null;
  }
  for (let index = 0; index < cooldowns.length; index += 1) {
    cooldowns[index] = Math.max(0, cooldowns[index] - 1);
  }
  target.attack_wait = Math.max(0, target.attack_wait - 1);
  mage.mana = Math.min(scenario.mage.mana_max, mage.mana + scenario.mage.mana_regen);
}

function mageTurn(spells, cooldowns, mage, target, scenario) {
  const index = cooldowns.findIndex((value) => value === 0);
  if (index < 0 || spells[index].mana > mage.mana) {
    mage.mana = Math.min(scenario.mage.mana_max, mage.mana + scenario.mage.mana_regen);
    return;
  }
  const spell = spells[index];
  mage.mana -= spell.mana;
  cooldowns[index] = spell.cooldown;
  for (let count = 0; count < spell.strikes && target.hp > 0; count += 1) strike(spell, target);
}

function challengerTurn(mage, target) {
  if (target.attack_wait > 0) return;
  mage.hp -= Math.max(1, target.attack_power - mage.armor);
  target.attack_wait = target.attack_cooldown;
}

export function simulateDuel(mageHp, challenger, book, scenario) {
  const spells = book.map(compileSpell);
  const cooldowns = spells.map(() => 0);
  const mage = {
    hp: mageHp,
    mana: scenario.mage.mana_max,
    armor: scenario.mage.armor,
  };
  const target = freshTarget(challenger);

  for (let round = 1; round <= scenario.forge_rules.round_cap; round += 1) {
    upkeep(target, mage, cooldowns, scenario);
    if (target.hp <= 0) return { won: true, mage_hp: Math.floor(mage.hp), rounds: round };

    const effectiveSpeed =
      target.speed - (target.chill_rounds > 0 ? STATUS_RULES.chill_speed_penalty : 0);
    const turns =
      scenario.mage.speed >= effectiveSpeed
        ? [
            () => mageTurn(spells, cooldowns, mage, target, scenario),
            () => challengerTurn(mage, target),
          ]
        : [
            () => challengerTurn(mage, target),
            () => mageTurn(spells, cooldowns, mage, target, scenario),
          ];

    for (const turn of turns) {
      turn();
      if (target.hp <= 0) return { won: true, mage_hp: Math.max(0, Math.floor(mage.hp)), rounds: round };
      if (mage.hp <= 0) return { won: false, mage_hp: 0, rounds: round, stalled: false };
    }
  }
  return {
    won: false,
    mage_hp: Math.max(0, Math.floor(mage.hp)),
    rounds: scenario.forge_rules.round_cap,
    stalled: true,
  };
}
