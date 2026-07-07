import { deriveSwarm } from "./combat.mjs";
import { CASTES } from "./data/castes.mjs";
import { ARCHETYPES } from "./data/enemies.mjs";
import { BRANCHES, TRAITS, canRaise, raiseCost, specializedBranch, traitLevel } from "./data/traits.mjs";
import { larvaeIncome, mpIncome } from "./index.mjs";

function traitMenu(traits) {
  const menu = {};
  for (const [id, entry] of Object.entries(TRAITS)) {
    const gate = canRaise(traits, id);
    menu[id] = {
      branch: entry.branch,
      tier: entry.tier,
      effect: entry.effect,
      level: traitLevel(traits, id),
      next_cost: raiseCost(traits, id),
      can_raise: gate.ok,
      locked_reason: gate.reason,
    };
  }
  return menu;
}

function casteCatalog() {
  const catalog = {};
  for (const [id, entry] of Object.entries(CASTES)) catalog[id] = { ...entry };
  return catalog;
}

function swarmStats(swarm) {
  const d = deriveSwarm(swarm);
  return {
    armor: d.armor,
    damage_reduction: d.dr,
    soldier_attack: d.soldierAttack,
    percent_damage: d.pct,
    plague_damage: d.dot,
    initiative: d.initiative,
    strike_multiplier: d.strikeMult,
    blitz: d.blitz,
    soldier_toughness: d.soldierTough,
    worker_toughness: d.workerTough,
    queen_toughness: d.queenTough,
  };
}

function waveView(wave) {
  if (!wave) return null;
  return {
    index: wave.index,
    archetype: wave.archetype,
    hp: wave.hp,
    attack: wave.attack,
    armor: wave.armor,
    speed: wave.speed,
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const complete = run.status === "complete";
  const current = complete ? null : run.roster[run.wave];
  return {
    level: game.level,
    seed: game.seed,
    campaign_name: cfg.name,
    waves_total: run.waves,
    wave: complete ? run.waves : run.wave + 1,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    waves_cleared: run.waves_cleared,
    wave_points_total: run.wave_points_total,
    mutation_points: run.mutation_points,
    larvae: run.larvae,
    swarm: {
      castes: { ...run.swarm.castes },
      traits: { ...run.swarm.traits },
      specialization: specializedBranch(run.swarm.traits),
      stats: swarmStats(run.swarm),
    },
    income_preview: {
      mutation_points: mpIncome(run.swarm, cfg),
      larvae: larvaeIncome(run.swarm, cfg),
    },
    current_wave: waveView(current),
    roster: run.roster.map(waveView),
    trait_menu: traitMenu(run.swarm.traits),
    branches: [...BRANCHES],
    caste_catalog: casteCatalog(),
    archetypes: ARCHETYPES,
    round_cap: cfg.round_cap,
    last_wave: run.last_wave,
    server_info: serverInfo(),
  };
}
