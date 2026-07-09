import { deriveColony } from "./combat.mjs";
import { CASTES } from "./data/castes.mjs";
import { ARCHETYPES } from "./data/raids.mjs";
import { GALLERIES, CHAMBERS, canDig, digCost, specializedGallery, chamberLevel } from "./data/chambers.mjs";
import { foodIncome, forageIncome, settleFood } from "./index.mjs";

function chamberMenu(chambers) {
  const menu = {};
  for (const [id, entry] of Object.entries(CHAMBERS)) {
    const gate = canDig(chambers, id);
    menu[id] = {
      gallery: entry.gallery,
      depth: entry.depth,
      effect: entry.effect,
      level: chamberLevel(chambers, id),
      next_cost: digCost(chambers, id),
      can_dig: gate.ok,
      sealed_reason: gate.reason,
    };
  }
  return menu;
}

function casteCatalog() {
  const catalog = {};
  for (const [id, entry] of Object.entries(CASTES)) catalog[id] = { ...entry };
  return catalog;
}

function colonyStats(colony) {
  const d = deriveColony(colony);
  return {
    armor: d.armor,
    damage_reduction: d.dr,
    soldier_attack: d.soldierAttack,
    percent_damage: d.pct,
    spore_damage: d.dot,
    initiative: d.initiative,
    strike_multiplier: d.strikeMult,
    burst: d.burst,
    soldier_toughness: d.soldierTough,
    forager_toughness: d.foragerTough,
    major_toughness: d.majorTough,
  };
}

function raidView(raid) {
  if (!raid) return null;
  return {
    index: raid.index,
    archetype: raid.archetype,
    hp: raid.hp,
    attack: raid.attack,
    armor: raid.armor,
    speed: raid.speed,
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const complete = run.status === "complete";
  const current = complete ? null : run.roster[run.raid];
  return {
    level: game.level,
    seed: game.seed,
    run_name: cfg.name,
    raids_total: run.raids,
    raid: complete ? run.raids : run.raid + 1,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    raids_cleared: run.raids_cleared,
    raid_points_total: run.raid_points_total,
    forage: run.forage,
    food: run.food,
    food_cap: cfg.food_cap,
    spoilage: cfg.spoilage,
    queen_hp: run.queen_hp,
    queen_max: run.queen_max,
    queen_regen: cfg.queen_regen,
    colony: {
      castes: { ...run.colony.castes },
      chambers: { ...run.colony.chambers },
      specialization: specializedGallery(run.colony.chambers),
      stats: colonyStats(run.colony),
    },
    income_preview: {
      forage: forageIncome(run.colony, cfg),
      food: foodIncome(run.colony, cfg),
      food_after_settle: settleFood(run.food, foodIncome(run.colony, cfg), cfg),
    },
    current_raid: raidView(current),
    roster: run.roster.map(raidView),
    chamber_menu: chamberMenu(run.colony.chambers),
    galleries: [...GALLERIES],
    caste_catalog: casteCatalog(),
    archetypes: ARCHETYPES,
    round_cap: cfg.round_cap,
    last_raid: run.last_raid,
    server_info: serverInfo(),
  };
}
