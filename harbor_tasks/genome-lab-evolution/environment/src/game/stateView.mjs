import { deriveCulture, inbreedingFactor } from "./combat.mjs";
import { ROLES } from "./data/roles.mjs";
import { ARCHETYPES } from "./data/trials.mjs";
import { LINEAGES, GENES, canSplice, spliceCost, specializedLineage, geneLevel, expressedLevel } from "./data/genes.mjs";
import { nutrientIncome, rpIncome, settleNutrients } from "./index.mjs";

function geneMenu(genes) {
  const menu = {};
  for (const [id, entry] of Object.entries(GENES)) {
    const gate = canSplice(genes, id);
    menu[id] = {
      lineage: entry.lineage,
      tier: entry.tier,
      effect: entry.effect,
      tradeoff: entry.tradeoff || null,
      level: geneLevel(genes, id),
      expressed: expressedLevel(genes, id),
      next_cost: spliceCost(genes, id),
      can_splice: gate.ok,
      locked_reason: gate.reason,
    };
  }
  return menu;
}

function roleCatalog() {
  const catalog = {};
  for (const [id, entry] of Object.entries(ROLES)) catalog[id] = { ...entry };
  return catalog;
}

function cultureStats(culture, cfg) {
  const d = deriveCulture(culture);
  return {
    armor: d.armor,
    damage_reduction: d.dr,
    defender_attack: d.defenderAttack,
    percent_damage: d.pct,
    sterilize_damage: d.dot,
    initiative: d.initiative,
    strike_multiplier: d.strikeMult,
    burst: d.burst,
    defender_toughness: d.defenderTough,
    collector_toughness: d.collectorTough,
    curator_toughness: d.curatorTough,
    inbreeding_factor: inbreedingFactor(culture, cfg),
  };
}

function trialView(trial) {
  if (!trial) return null;
  return {
    index: trial.index,
    archetype: trial.archetype,
    hp: trial.hp,
    attack: trial.attack,
    armor: trial.armor,
    speed: trial.speed,
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const complete = run.status === "complete";
  const current = complete ? null : run.roster[run.generation];
  return {
    level: game.level,
    seed: game.seed,
    run_name: cfg.name,
    generations_total: run.generations,
    generation: complete ? run.generations : run.generation + 1,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    generations_cleared: run.generations_cleared,
    generation_points_total: run.generation_points_total,
    research_points: run.research_points,
    nutrients: run.nutrients,
    nutrient_cap: cfg.nutrient_cap,
    drift: cfg.drift,
    viability_hp: run.viability_hp,
    viability_max: run.viability_max,
    viability_regen: cfg.viability_regen,
    culture: {
      roles: { ...run.culture.roles },
      genes: { ...run.culture.genes },
      specialization: specializedLineage(run.culture.genes),
      stats: cultureStats(run.culture, cfg),
    },
    income_preview: {
      research_points: rpIncome(run.culture, cfg),
      nutrients: nutrientIncome(run.culture, cfg),
      nutrients_after_settle: settleNutrients(run.nutrients, nutrientIncome(run.culture, cfg), cfg),
    },
    current_trial: trialView(current),
    roster: run.roster.map(trialView),
    gene_menu: geneMenu(run.culture.genes),
    lineages: [...LINEAGES],
    role_catalog: roleCatalog(),
    archetypes: ARCHETYPES,
    round_cap: cfg.round_cap,
    inbreeding_safe: cfg.inbreeding_safe,
    last_trial: run.last_trial,
    server_info: serverInfo(),
  };
}
