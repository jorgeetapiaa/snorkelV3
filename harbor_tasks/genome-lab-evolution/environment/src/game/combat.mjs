import {
  ROLES,
  CURATOR_OFFENSE_CAP,
  CURATOR_OFFENSE_PER,
  CURATOR_REGEN_PER,
  DEFENDER_ATTACK,
} from "./data/roles.mjs";
import { GENES, expressedLevel, geneLevel, specializedLineage } from "./data/genes.mjs";

export const BASE_INITIATIVE = 10;
export const STERILIZE_BURST = 40;

function lvl(genes, id) {
  return expressedLevel(genes, id);
}

function applyTradeoffs(genes, base) {
  const out = { ...base };
  for (const [id, entry] of Object.entries(GENES)) {
    if (!entry.tradeoff) continue;
    const lv = geneLevel(genes, id);
    if (lv <= 0) continue;
    for (const [key, perLevel] of Object.entries(entry.tradeoff)) {
      out[key] = (out[key] || 0) - perLevel * lv;
    }
  }
  return out;
}

// Inbreeding depression once a lineage is committed: if curators are too small a
// share of the culture, combat stats are penalized.
export function inbreedingFactor(culture, cfg) {
  const spec = specializedLineage(culture.genes);
  if (spec === null) return 1;
  const roles = culture.roles;
  const total = roles.collectors + roles.defenders + roles.curators;
  if (total <= 0) return cfg.inbreeding_floor;
  const ratio = roles.curators / total;
  if (ratio >= cfg.inbreeding_safe) return 1;
  const gap = cfg.inbreeding_safe - ratio;
  return Math.max(cfg.inbreeding_floor, 1 - cfg.inbreeding_penalty * (gap / cfg.inbreeding_safe));
}

export function deriveCulture(culture) {
  const g = culture.genes;
  const toughBonus =
    GENES.extremozyme.effect.tough * lvl(g, "extremozyme") + GENES.spines.effect.tough * lvl(g, "spines");
  let stats = {
    armor: GENES.thermoadapt.effect.armor * lvl(g, "thermoadapt") + GENES.keratin.effect.armor * lvl(g, "keratin"),
    dr: GENES.chaperone.effect.dr * lvl(g, "chaperone") + GENES.reflex.effect.dr * lvl(g, "reflex"),
    toughBonus,
    flat: GENES.antigens.effect.flat * lvl(g, "antigens"),
    pct: GENES.antibodies.effect.pct * lvl(g, "antibodies"),
    dot: GENES.sterilize.effect.dot * lvl(g, "sterilize"),
    initiative: BASE_INITIATIVE + 2 * (lvl(g, "thermoadapt") + lvl(g, "keratin") + lvl(g, "antigens")),
    strikeMult: 1 + 0.1 * (lvl(g, "chaperone") + lvl(g, "reflex") + lvl(g, "antibodies")),
    burst: lvl(g, "sterilize"),
  };
  stats = applyTradeoffs(g, stats);
  return {
    armor: Math.max(0, stats.armor),
    dr: Math.max(0, Math.min(0.6, stats.dr)),
    pct: Math.max(0, stats.pct),
    dot: Math.max(0, stats.dot),
    initiative: Math.max(1, stats.initiative),
    strikeMult: Math.max(1, stats.strikeMult),
    burst: stats.burst,
    defenderAttack: DEFENDER_ATTACK + stats.flat,
    defenderTough: ROLES.defender.toughness + stats.toughBonus,
    collectorTough: ROLES.collector.toughness + Math.floor(stats.toughBonus * 0.5),
    curatorTough: ROLES.curator.toughness + stats.toughBonus,
  };
}

function curatorBuff(curators) {
  return 1 + Math.min(CURATOR_OFFENSE_CAP, CURATOR_OFFENSE_PER * curators);
}

export function resolveTrial(culture, viabilityHp, viabilityMax, trial, cfg) {
  const d = deriveCulture(culture);
  const breed = inbreedingFactor(culture, cfg);
  let collectors = culture.roles.collectors;
  let defenders = culture.roles.defenders;
  let curators = culture.roles.curators;
  let vHp = viabilityHp;
  const startDefenders = defenders;
  let enemyHp = trial.hp;
  const enemyMax = trial.hp;
  let burstUsed = false;
  let rounds = 0;

  const cultureStrike = () => {
    const offense = defenders * d.defenderAttack * d.strikeMult * curatorBuff(curators) * breed;
    let dmg = Math.max(1, Math.floor(offense) - trial.armor) + d.pct * enemyMax + d.dot;
    if (!burstUsed && d.burst > 0) {
      dmg += d.burst * STERILIZE_BURST;
      burstUsed = true;
    }
    enemyHp -= Math.floor(dmg);
  };

  const enemyStrike = () => {
    let pool = Math.max(1, Math.floor(trial.attack * (1 - d.dr)) - d.armor);
    const killD = Math.min(defenders, Math.floor(pool / Math.max(1, d.defenderTough * breed)));
    defenders -= killD;
    pool -= killD * d.defenderTough;
    if (defenders === 0) {
      const killC = Math.min(curators, Math.floor(pool / Math.max(1, d.curatorTough * breed)));
      curators -= killC;
      pool -= killC * d.curatorTough;
      if (curators === 0 && pool > 0) {
        vHp -= pool;
      }
    }
  };

  for (let r = 1; r <= cfg.round_cap; r += 1) {
    rounds = r;
    const cultureFirst = d.initiative >= trial.speed;
    if (cultureFirst) {
      cultureStrike();
      if (enemyHp <= 0) break;
      enemyStrike();
      if (vHp <= 0) break;
    } else {
      enemyStrike();
      if (vHp <= 0) break;
      cultureStrike();
      if (enemyHp <= 0) break;
    }
    if (curators > 0 && defenders < startDefenders) {
      defenders = Math.min(startDefenders, defenders + Math.floor(CURATOR_REGEN_PER * curators));
    }
  }

  const collapsed = vHp <= 0;
  return {
    cleared: enemyHp <= 0 && !collapsed,
    culture_collapsed: collapsed,
    inbreeding_factor: breed,
    rounds,
    survivors: { collectors, defenders, curators },
    viability_hp: Math.max(0, vHp),
    viability_max: viabilityMax,
    enemy_hp_left: Math.max(0, enemyHp),
  };
}
