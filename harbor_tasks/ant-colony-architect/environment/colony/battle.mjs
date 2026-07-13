import {
  CASTES,
  CHAMBERS,
  MAJOR_OFFENSE_CAP,
  MAJOR_OFFENSE_PER,
  MAJOR_REGEN_PER,
  SOLDIER_ATTACK,
  chamberLevel,
} from "./catalog.mjs";

const BASE_INITIATIVE = 10;
const WARREN_BURST = 40;
const BEETLE_ATTACK_MULTIPLIER = 1.35;
const SWARM_LATE_MULTIPLIER = 1.75;
const TERMITE_ARMOR_MULTIPLIER = 2;
const TERMITE_PHYSICAL_MULTIPLIER = 0.55;

export function colonyStats(colony) {
  const chambers = colony.chambers;
  const armor = CHAMBERS.palisade.effect.armor * chamberLevel(chambers, "palisade");
  const damageReduction = Math.min(
    0.6,
    CHAMBERS.moat.effect.dr * chamberLevel(chambers, "moat"),
  );
  const toughnessBonus = CHAMBERS.vault.effect.tough * chamberLevel(chambers, "vault");
  const flatDamage = CHAMBERS.formic.effect.flat * chamberLevel(chambers, "formic");
  const percentDamage = CHAMBERS.acid.effect.pct * chamberLevel(chambers, "acid");
  const sporeDamage = CHAMBERS.spore.effect.dot * chamberLevel(chambers, "spore");
  const initiative =
    BASE_INITIATIVE +
    CHAMBERS.galleries.effect.initiative * chamberLevel(chambers, "galleries");
  const strikeMultiplier =
    1 + CHAMBERS.broodcomb.effect.strike * chamberLevel(chambers, "broodcomb");
  return {
    armor,
    damage_reduction: damageReduction,
    flat_damage: flatDamage,
    percent_damage: percentDamage,
    spore_damage: sporeDamage,
    initiative,
    strike_multiplier: strikeMultiplier,
    burst: chamberLevel(chambers, "warren"),
    soldier_attack: SOLDIER_ATTACK + flatDamage,
    soldier_toughness: CASTES.soldier.toughness + toughnessBonus,
    forager_toughness: CASTES.forager.toughness + Math.floor(toughnessBonus * 0.5),
    major_toughness: CASTES.major.toughness + toughnessBonus,
  };
}

function majorMultiplier(majors) {
  return 1 + Math.min(MAJOR_OFFENSE_CAP, MAJOR_OFFENSE_PER * majors);
}

export function fightRaid(colony, queenHp, queenMax, raid, config) {
  const stats = colonyStats(colony);
  const foragers = colony.castes.foragers;
  let soldiers = colony.castes.soldiers;
  let majors = colony.castes.majors;
  let queen = queenHp;
  let enemyHp = raid.hp;
  const startingSoldiers = soldiers;
  let burstUsed = false;
  let rounds = 0;

  const colonyStrike = () => {
    const offense =
      soldiers * stats.soldier_attack * stats.strike_multiplier * majorMultiplier(majors);
    const armor =
      raid.archetype === "termite"
        ? Math.ceil(raid.armor * TERMITE_ARMOR_MULTIPLIER)
        : raid.armor;
    let physical = Math.max(1, offense - armor);
    if (raid.archetype === "termite") physical *= TERMITE_PHYSICAL_MULTIPLIER;
    let damage =
      physical + stats.percent_damage * raid.hp + stats.spore_damage;
    if (!burstUsed && stats.burst > 0) {
      damage += stats.burst * WARREN_BURST;
      burstUsed = true;
    }
    enemyHp -= Math.floor(damage);
  };

  const enemyStrike = () => {
    let attack = raid.attack;
    if (raid.archetype === "beetle") attack *= BEETLE_ATTACK_MULTIPLIER;
    if (raid.archetype === "swarm" && stats.initiative < raid.speed) {
      attack *= SWARM_LATE_MULTIPLIER;
    }
    let pool = Math.max(
      1,
      Math.floor(attack * (1 - stats.damage_reduction)) - stats.armor,
    );
    const soldierLoss = Math.min(
      soldiers,
      Math.floor(pool / stats.soldier_toughness),
    );
    soldiers -= soldierLoss;
    pool -= soldierLoss * stats.soldier_toughness;
    if (soldiers === 0) {
      const majorLoss = Math.min(majors, Math.floor(pool / stats.major_toughness));
      majors -= majorLoss;
      pool -= majorLoss * stats.major_toughness;
      if (majors === 0 && pool > 0) queen -= pool;
    }
  };

  for (let round = 1; round <= config.round_cap; round += 1) {
    rounds = round;
    if (stats.initiative >= raid.speed) {
      colonyStrike();
      if (enemyHp <= 0) break;
      enemyStrike();
      if (queen <= 0) break;
    } else {
      enemyStrike();
      if (queen <= 0) break;
      colonyStrike();
      if (enemyHp <= 0) break;
    }
    if (majors > 0 && soldiers < startingSoldiers) {
      soldiers = Math.min(
        startingSoldiers,
        soldiers + Math.floor(MAJOR_REGEN_PER * majors),
      );
    }
  }

  const queenSlain = queen <= 0;
  return {
    cleared: enemyHp <= 0 && !queenSlain,
    queen_slain: queenSlain,
    rounds,
    survivors: { foragers, soldiers, majors },
    queen_hp: Math.max(0, queen),
    queen_max: queenMax,
    enemy_hp_left: Math.max(0, enemyHp),
  };
}
