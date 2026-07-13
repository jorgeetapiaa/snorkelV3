import {
  CASTES,
  MAJOR_OFFENSE_CAP,
  MAJOR_OFFENSE_PER,
  MAJOR_REGEN_PER,
  SOLDIER_ATTACK,
} from "./data/castes.mjs";
import { CHAMBERS, chamberLevel } from "./data/chambers.mjs";

// Fixed combat constants. The per-level round cap lives in the level config.
export const BASE_INITIATIVE = 10;
export const WARREN_BURST = 40;
export const BEETLE_ATTACK_MULT = 1.35;
export const SWARM_LATE_ATTACK_MULT = 1.75;
export const TERMITE_ARMOR_MULT = 2;
export const TERMITE_PHYSICAL_MULT = 0.55;

function lvl(chambers, id) {
  return chamberLevel(chambers, id);
}

// Derive the colony's count-independent combat coefficients from its chambers. The
// per-round offense and casualties are computed from these together with the live
// caste counts inside resolveRaid.
export function deriveColony(colony) {
  const c = colony.chambers;
  const armor = CHAMBERS.palisade.effect.armor * lvl(c, "palisade");
  const dr = Math.min(0.6, CHAMBERS.moat.effect.dr * lvl(c, "moat"));
  const toughBonus = CHAMBERS.vault.effect.tough * lvl(c, "vault");
  const flat = CHAMBERS.formic.effect.flat * lvl(c, "formic");
  const pct = CHAMBERS.acid.effect.pct * lvl(c, "acid");
  const dot = CHAMBERS.spore.effect.dot * lvl(c, "spore");
  const initiative = BASE_INITIATIVE + CHAMBERS.galleries.effect.initiative * lvl(c, "galleries");
  const strikeMult = 1 + CHAMBERS.broodcomb.effect.strike * lvl(c, "broodcomb");
  const burst = lvl(c, "warren");
  return {
    armor,
    dr,
    pct,
    dot,
    initiative,
    strikeMult,
    burst,
    soldierAttack: SOLDIER_ATTACK + flat,
    soldierTough: CASTES.soldier.toughness + toughBonus,
    foragerTough: CASTES.forager.toughness + Math.floor(toughBonus * 0.5),
    majorTough: CASTES.major.toughness + toughBonus,
  };
}

function majorBuff(majors) {
  return 1 + Math.min(MAJOR_OFFENSE_CAP, MAJOR_OFFENSE_PER * majors);
}

// Resolve one raid as a deterministic attrition battle between the colony and the
// enemy raid. The colony's offense and its front line shrink as soldiers fall, and
// majors spawn soldiers back toward the raid's starting count each round. Casualties
// fall on soldiers first, then on the majors that guard the throne, and only once
// both are gone does the leftover attack pool strike the queen directly. Foragers
// stay deep in the tunnels and take no combat losses. The raid is repelled when the
// enemy health reaches zero while the queen still lives; if the queen's health hits
// zero the colony is lost, and if the round cap passes with the enemy still alive
// the colony is overrun.
export function resolveRaid(colony, queenHp, queenMax, raid, cfg) {
  const d = deriveColony(colony);
  let foragers = colony.castes.foragers;
  let soldiers = colony.castes.soldiers;
  let majors = colony.castes.majors;
  let qHp = queenHp;
  const startSoldiers = soldiers;
  let enemyHp = raid.hp;
  const enemyMax = raid.hp;
  let burstUsed = false;
  let rounds = 0;

  const colonyStrike = () => {
    const offense = soldiers * d.soldierAttack * d.strikeMult * majorBuff(majors);
    const effectiveArmor =
      raid.archetype === "termite" ? Math.ceil(raid.armor * TERMITE_ARMOR_MULT) : raid.armor;
    let physical = Math.max(1, offense - effectiveArmor);
    if (raid.archetype === "termite") physical *= TERMITE_PHYSICAL_MULT;
    let dmg = physical + d.pct * enemyMax + d.dot;
    if (!burstUsed && d.burst > 0) {
      dmg += d.burst * WARREN_BURST;
      burstUsed = true;
    }
    enemyHp -= Math.floor(dmg);
  };

  const enemyStrike = () => {
    let attack = raid.attack;
    if (raid.archetype === "beetle") attack *= BEETLE_ATTACK_MULT;
    if (raid.archetype === "swarm" && d.initiative < raid.speed) {
      attack *= SWARM_LATE_ATTACK_MULT;
    }
    let pool = Math.max(1, Math.floor(attack * (1 - d.dr)) - d.armor);
    const killS = Math.min(soldiers, Math.floor(pool / d.soldierTough));
    soldiers -= killS;
    pool -= killS * d.soldierTough;
    if (soldiers === 0) {
      const killM = Math.min(majors, Math.floor(pool / d.majorTough));
      majors -= killM;
      pool -= killM * d.majorTough;
      if (majors === 0 && pool > 0) {
        qHp -= pool;
      }
    }
  };

  for (let r = 1; r <= cfg.round_cap; r += 1) {
    rounds = r;
    const colonyFirst = d.initiative >= raid.speed;
    if (colonyFirst) {
      colonyStrike();
      if (enemyHp <= 0) break;
      enemyStrike();
      if (qHp <= 0) break;
    } else {
      enemyStrike();
      if (qHp <= 0) break;
      colonyStrike();
      if (enemyHp <= 0) break;
    }
    if (majors > 0 && soldiers < startSoldiers) {
      soldiers = Math.min(startSoldiers, soldiers + Math.floor(MAJOR_REGEN_PER * majors));
    }
  }

  const queenSlain = qHp <= 0;
  return {
    cleared: enemyHp <= 0 && !queenSlain,
    queen_slain: queenSlain,
    rounds,
    survivors: { foragers, soldiers, majors },
    queen_hp: Math.max(0, qHp),
    queen_max: queenMax,
    enemy_hp_left: Math.max(0, enemyHp),
  };
}
