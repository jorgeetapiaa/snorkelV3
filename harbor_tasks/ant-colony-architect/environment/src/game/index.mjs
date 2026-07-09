import { badRequest, conflict } from "../http/errors.mjs";
import { resolveRaid } from "./combat.mjs";
import { CASTES, casteData, colonyValue } from "./data/castes.mjs";
import { generateRaid } from "./data/raids.mjs";
import { CHAMBERS, canDig, chamberLevel } from "./data/chambers.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic run for a level and seed: the full ordered roster of
// enemy raids the colony will face. Every raid is generated from the seed and its
// index, so the whole run is fixed and foreseeable from the seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const roster = [];
  for (let index = 0; index < cfg.raids; index += 1) {
    roster.push(generateRaid(cfg, numericSeed, index));
  }
  return { cfg, raids: cfg.raids, roster };
}

export function forageIncome(colony, cfg) {
  return cfg.income.forage_base + Math.floor(cfg.income.forage_k * Math.sqrt(colony.castes.foragers));
}

export function foodIncome(colony, cfg) {
  return cfg.income.food_base + cfg.income.food_per_major * colony.castes.majors;
}

// Between-raid food handling: stored food first spoils by the level's spoilage
// rate, then the raid's food income is added, and finally the granary storage cap
// discards any surplus. Forage does not spoil.
export function settleFood(currentFood, income, cfg) {
  const kept = Math.floor(currentFood * (1 - cfg.spoilage));
  return Math.min(cfg.food_cap, kept + income);
}

export class AntColonyGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, raids, roster } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      raids,
      roster,
      raid: 0,
      colony: { castes: { ...cfg.start }, chambers: {} },
      queen_hp: cfg.queen_max,
      queen_max: cfg.queen_max,
      forage: cfg.start_forage,
      food: cfg.start_food,
      raids_cleared: 0,
      raid_points_total: 0,
      status: "active",
      end_reason: null,
      score: colonyValue(cfg.start),
      last_raid: null,
    };
  }

  get status() {
    return this.run.status;
  }

  get end_reason() {
    return this.run.end_reason;
  }

  get score() {
    return this.run.score;
  }

  act(action) {
    if (this.run.status === "complete") {
      throw conflict("the colony run is already complete");
    }
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}

function recomputeScore(run) {
  run.score = run.raid_points_total + colonyValue(run.colony.castes);
}

// Resolve one decision. action is one of:
//   { type: "dig", chamber, levels }   spend forage to dig a chamber deeper
//   { type: "brood", caste, count }    spend food to raise brood into a caste
//   { type: "advance" }                fight the current raid
// Mutates run and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the colony run is already complete");
  const report = { raid: run.raid + 1, type: action.type, events: [] };

  if (action.type === "dig") {
    const chamber = action.chamber;
    if (!CHAMBERS[chamber]) throw badRequest(`unknown chamber ${chamber}`);
    const levels = action.levels === undefined ? 1 : action.levels;
    if (!Number.isInteger(levels) || levels < 1 || levels > 100) {
      throw badRequest("dig levels must be an integer between 1 and 100");
    }
    const gate = canDig(run.colony.chambers, chamber);
    if (!gate.ok) throw conflict(`cannot dig ${chamber}: ${gate.reason}`);
    let cost = 0;
    const current = chamberLevel(run.colony.chambers, chamber);
    for (let i = 1; i <= levels; i += 1) cost += current + i;
    if (run.forage < cost) throw conflict("not enough forage");
    run.colony.chambers[chamber] = current + levels;
    run.forage -= cost;
    report.events.push({ kind: "dig", chamber, levels, level: run.colony.chambers[chamber], cost });
    recomputeScore(run);
    return report;
  }

  if (action.type === "brood") {
    const caste = action.caste;
    if (!CASTES[caste]) throw badRequest(`unknown caste ${caste}`);
    const count = action.count;
    if (!Number.isInteger(count) || count < 1 || count > 100000) {
      throw badRequest("brood count must be an integer between 1 and 100000");
    }
    const cost = count * casteData(caste).food_cost;
    if (run.food < cost) throw conflict("not enough food");
    run.colony.castes[`${caste}s`] += count;
    run.food -= cost;
    report.events.push({ kind: "brood", caste, count, cost, castes: { ...run.colony.castes } });
    recomputeScore(run);
    return report;
  }

  if (action.type === "advance") {
    const raid = run.roster[run.raid];
    const result = resolveRaid(run.colony, run.queen_hp, run.queen_max, raid, cfg);
    run.colony.castes = result.survivors;
    run.queen_hp = result.queen_hp;
    run.last_raid = { raid: run.raid + 1, archetype: raid.archetype, ...result };
    report.result = result;
    report.raid_archetype = raid.archetype;

    if (result.cleared) {
      run.raids_cleared += 1;
      const raidPoints = cfg.score.raid_base + cfg.score.raid_grow * run.raid;
      run.raid_points_total += raidPoints;
      report.raid_points = raidPoints;
      const forage = forageIncome(run.colony, cfg);
      const food = foodIncome(run.colony, cfg);
      run.forage += forage;
      run.food = settleFood(run.food, food, cfg);
      run.queen_hp = Math.min(run.queen_max, run.queen_hp + cfg.queen_regen);
      report.income = { forage, food, food_stored: run.food, queen_hp: run.queen_hp };
      report.events.push({ kind: "raid_repelled", raid: run.raid + 1, points: raidPoints });
      run.raid += 1;
      if (run.raid >= run.raids) {
        run.status = "complete";
        run.end_reason = "colony_triumphant";
      }
    } else {
      run.status = "complete";
      run.end_reason = result.queen_slain ? "queen_slain" : "overrun";
      report.events.push({ kind: run.end_reason, raid: run.raid + 1 });
    }
    recomputeScore(run);
    return report;
  }

  throw conflict("unknown action type");
}
