import { colonyStats, fightRaid } from "./battle.mjs";
import { ARCHETYPES, raidRoster, tierConfig } from "./campaigns.mjs";
import {
  CASTES,
  CHAMBERS,
  GALLERIES,
  canDig,
  chamberLevel,
  colonyValue,
  digCost,
  specializedGallery,
} from "./catalog.mjs";

function scoreCampaign(run) {
  run.score = run.raid_points + colonyValue(run.colony.castes);
}

function forageIncome(run) {
  return (
    run.config.income.forage_base +
    Math.floor(run.config.income.forage_k * Math.sqrt(run.colony.castes.foragers))
  );
}

function foodIncome(run) {
  return (
    run.config.income.food_base +
    run.config.income.food_per_major * run.colony.castes.majors
  );
}

function settleFood(run, income) {
  const kept = Math.floor(run.food * (1 - run.config.spoilage));
  return Math.min(run.config.food_cap, kept + income);
}

function validateTurn(turn) {
  if (!turn || typeof turn !== "object" || Array.isArray(turn)) {
    throw new Error("policy must return one turn object");
  }
  if (turn.type === "advance") return { type: "advance" };
  if (turn.type === "dig") {
    if (typeof turn.chamber !== "string" || !(turn.chamber in CHAMBERS)) {
      throw new Error("dig turn has an unknown chamber");
    }
    const levels = turn.levels === undefined ? 1 : turn.levels;
    if (!Number.isInteger(levels) || levels < 1 || levels > 100) {
      throw new Error("dig levels must be an integer from 1 through 100");
    }
    return { type: "dig", chamber: turn.chamber, levels };
  }
  if (turn.type === "brood") {
    if (typeof turn.caste !== "string" || !(turn.caste in CASTES)) {
      throw new Error("brood turn has an unknown caste");
    }
    if (!Number.isInteger(turn.count) || turn.count < 1 || turn.count > 100000) {
      throw new Error("brood count must be a positive integer no greater than 100000");
    }
    return { type: "brood", caste: turn.caste, count: turn.count };
  }
  throw new Error("turn type must be dig, brood, or advance");
}

export function newCampaign(tier, seed) {
  if (!Number.isInteger(seed) || seed < 0 || seed > 2147483647) {
    throw new Error("campaign seed must be a 32-bit nonnegative integer");
  }
  const config = tierConfig(tier);
  const run = {
    tier,
    seed,
    config,
    roster: raidRoster(config, seed),
    raid_index: 0,
    colony: { castes: { ...config.start }, chambers: {} },
    queen_hp: config.queen_max,
    forage: config.start_forage,
    food: config.start_food,
    raids_cleared: 0,
    raid_points: 0,
    status: "active",
    end_reason: null,
    score: colonyValue(config.start),
    last_raid: null,
  };
  return run;
}

export function applyTurn(run, candidate) {
  if (run.status !== "active") throw new Error("campaign is already complete");
  const turn = validateTurn(candidate);

  if (turn.type === "dig") {
    const gate = canDig(run.colony.chambers, turn.chamber);
    if (!gate.ok) throw new Error(`cannot dig ${turn.chamber}: ${gate.reason}`);
    const current = chamberLevel(run.colony.chambers, turn.chamber);
    let cost = 0;
    for (let level = 1; level <= turn.levels; level += 1) cost += current + level;
    if (run.forage < cost) throw new Error("not enough forage for dig turn");
    run.colony.chambers[turn.chamber] = current + turn.levels;
    run.forage -= cost;
    scoreCampaign(run);
    return;
  }

  if (turn.type === "brood") {
    const cost = CASTES[turn.caste].food_cost * turn.count;
    if (run.food < cost) throw new Error("not enough food for brood turn");
    run.colony.castes[`${turn.caste}s`] += turn.count;
    run.food -= cost;
    scoreCampaign(run);
    return;
  }

  const raid = run.roster[run.raid_index];
  const result = fightRaid(
    run.colony,
    run.queen_hp,
    run.config.queen_max,
    raid,
    run.config,
  );
  run.colony.castes = result.survivors;
  run.queen_hp = result.queen_hp;
  run.last_raid = {
    number: run.raid_index + 1,
    archetype: raid.archetype,
    ...result,
  };

  if (result.cleared) {
    run.raids_cleared += 1;
    run.raid_points +=
      run.config.score.raid_base + run.config.score.raid_grow * run.raid_index;
    run.forage += forageIncome(run);
    run.food = settleFood(run, foodIncome(run));
    run.queen_hp = Math.min(
      run.config.queen_max,
      run.queen_hp + run.config.queen_regen,
    );
    run.raid_index += 1;
    if (run.raid_index === run.config.raids) {
      run.status = "complete";
      run.end_reason = "colony_triumphant";
    }
  } else {
    run.status = "complete";
    run.end_reason = result.queen_slain ? "queen_slain" : "overrun";
  }
  scoreCampaign(run);
}

function chamberMenu(chambers) {
  return Object.fromEntries(
    Object.entries(CHAMBERS).map(([id, chamber]) => {
      const gate = canDig(chambers, id);
      return [
        id,
        {
          gallery: chamber.gallery,
          depth: chamber.depth,
          effect: { ...chamber.effect },
          level: chamberLevel(chambers, id),
          next_cost: digCost(chambers, id),
          can_dig: gate.ok,
          sealed_reason: gate.reason,
        },
      ];
    }),
  );
}

function raidView(raid) {
  return raid ? { ...raid } : null;
}

export function observeCampaign(run) {
  const complete = run.status === "complete";
  const previewFood = foodIncome(run);
  return {
    tier: run.tier,
    seed: run.seed,
    campaign_name: run.config.name,
    raid: complete ? run.config.raids : run.raid_index + 1,
    raids_total: run.config.raids,
    raids_cleared: run.raids_cleared,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    score_target: run.config.score_target,
    raid_points: run.raid_points,
    forage: run.forage,
    food: run.food,
    food_cap: run.config.food_cap,
    spoilage: run.config.spoilage,
    queen: {
      hp: run.queen_hp,
      max_hp: run.config.queen_max,
      regen: run.config.queen_regen,
    },
    colony: {
      castes: { ...run.colony.castes },
      chambers: { ...run.colony.chambers },
      specialization: specializedGallery(run.colony.chambers),
      stats: colonyStats(run.colony),
    },
    income_preview: {
      forage: forageIncome(run),
      food: previewFood,
      food_after_spoilage: settleFood(run, previewFood),
    },
    current_raid: complete ? null : raidView(run.roster[run.raid_index]),
    raid_roster: run.roster.map(raidView),
    chamber_menu: chamberMenu(run.colony.chambers),
    galleries: [...GALLERIES],
    caste_catalog: structuredClone(CASTES),
    raid_archetypes: structuredClone(ARCHETYPES),
    round_cap: run.config.round_cap,
    last_raid: run.last_raid ? structuredClone(run.last_raid) : null,
  };
}
