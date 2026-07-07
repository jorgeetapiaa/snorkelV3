import {
  CASTES,
  QUEEN_OFFENSE_CAP,
  QUEEN_OFFENSE_PER,
  QUEEN_REGEN_PER,
  SOLDIER_ATTACK,
} from "./data/castes.mjs";
import { TRAITS, traitLevel } from "./data/traits.mjs";

// Fixed combat constants. The per-level round cap lives in the level config.
export const BASE_INITIATIVE = 10;
export const BLITZ_BURST = 40;

function lvl(traits, id) {
  return traitLevel(traits, id);
}

// Derive the swarm's count-independent combat coefficients from its traits. The
// per-round offense and casualties are computed from these together with the live
// caste counts inside resolveWave.
export function deriveSwarm(swarm) {
  const t = swarm.traits;
  const armor = TRAITS.chitin.effect.armor * lvl(t, "chitin");
  const dr = Math.min(0.6, TRAITS.plating.effect.dr * lvl(t, "plating"));
  const toughBonus = TRAITS.bulwark.effect.tough * lvl(t, "bulwark");
  const flat = TRAITS.toxin.effect.flat * lvl(t, "toxin");
  const pct = TRAITS.corrosion.effect.pct * lvl(t, "corrosion");
  const dot = TRAITS.plague.effect.dot * lvl(t, "plague");
  const initiative = BASE_INITIATIVE + TRAITS.sprint.effect.initiative * lvl(t, "sprint");
  const strikeMult = 1 + TRAITS.frenzy.effect.strike * lvl(t, "frenzy");
  const blitz = lvl(t, "blitz");
  return {
    armor,
    dr,
    pct,
    dot,
    initiative,
    strikeMult,
    blitz,
    soldierAttack: SOLDIER_ATTACK + flat,
    soldierTough: CASTES.soldier.toughness + toughBonus,
    workerTough: CASTES.worker.toughness + Math.floor(toughBonus * 0.5),
    queenTough: CASTES.queen.toughness + toughBonus,
  };
}

function queenBuff(queens) {
  return 1 + Math.min(QUEEN_OFFENSE_CAP, QUEEN_OFFENSE_PER * queens);
}

// Resolve one wave as a deterministic attrition battle between the swarm and the
// enemy wave. The swarm's offense and its front line shrink as soldiers fall, and
// queens spawn soldiers back toward the wave's starting count each round. The wave
// is cleared if the enemy health reaches zero before the swarm loses all its
// fighters and before the round cap; otherwise the swarm is overrun.
export function resolveWave(swarm, wave, cfg) {
  const d = deriveSwarm(swarm);
  let workers = swarm.castes.workers;
  let soldiers = swarm.castes.soldiers;
  let queens = swarm.castes.queens;
  const startSoldiers = soldiers;
  let enemyHp = wave.hp;
  const enemyMax = wave.hp;
  let blitzUsed = false;
  let rounds = 0;

  const swarmStrike = () => {
    const offense = soldiers * d.soldierAttack * d.strikeMult * queenBuff(queens);
    let dmg = Math.max(1, offense - wave.armor) + d.pct * enemyMax + d.dot;
    if (!blitzUsed && d.blitz > 0) {
      dmg += d.blitz * BLITZ_BURST;
      blitzUsed = true;
    }
    enemyHp -= Math.floor(dmg);
  };

  const enemyStrike = () => {
    let pool = Math.max(1, Math.floor(wave.attack * (1 - d.dr)) - d.armor);
    const killS = Math.min(soldiers, Math.floor(pool / d.soldierTough));
    soldiers -= killS;
    pool -= killS * d.soldierTough;
    if (soldiers === 0) {
      const killW = Math.min(workers, Math.floor(pool / d.workerTough));
      workers -= killW;
      pool -= killW * d.workerTough;
      const killQ = Math.min(queens, Math.floor(pool / d.queenTough));
      queens -= killQ;
    }
  };

  for (let r = 1; r <= cfg.round_cap; r += 1) {
    rounds = r;
    if (soldiers + queens <= 0) break;
    const swarmFirst = d.initiative >= wave.speed;
    if (swarmFirst) {
      swarmStrike();
      if (enemyHp <= 0) break;
      enemyStrike();
    } else {
      enemyStrike();
      swarmStrike();
      if (enemyHp <= 0) break;
    }
    if (queens > 0 && soldiers < startSoldiers) {
      soldiers = Math.min(startSoldiers, soldiers + Math.floor(QUEEN_REGEN_PER * queens));
    }
  }

  return {
    cleared: enemyHp <= 0,
    rounds,
    survivors: { workers, soldiers, queens },
    enemy_hp_left: Math.max(0, enemyHp),
  };
}
