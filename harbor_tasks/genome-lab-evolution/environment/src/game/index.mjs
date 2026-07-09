import { badRequest, conflict } from "../http/errors.mjs";
import { resolveTrial } from "./combat.mjs";
import { ROLES, roleData, cultureValue } from "./data/roles.mjs";
import { generateTrial } from "./data/trials.mjs";
import { GENES, canSplice, geneLevel } from "./data/genes.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const roster = [];
  for (let index = 0; index < cfg.generations; index += 1) {
    roster.push(generateTrial(cfg, numericSeed, index));
  }
  return { cfg, generations: cfg.generations, roster };
}

export function rpIncome(culture, cfg) {
  return cfg.income.rp_base + Math.floor(cfg.income.rp_k * Math.sqrt(culture.roles.collectors));
}

export function nutrientIncome(culture, cfg) {
  return cfg.income.nutrient_base + cfg.income.nutrient_per_curator * culture.roles.curators;
}

export function settleNutrients(current, income, cfg) {
  const kept = Math.floor(current * (1 - cfg.drift));
  return Math.min(cfg.nutrient_cap, kept + income);
}

export class GenomeLabGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, generations, roster } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      generations,
      roster,
      generation: 0,
      culture: { roles: { ...cfg.start }, genes: {} },
      viability_hp: cfg.viability_max,
      viability_max: cfg.viability_max,
      research_points: cfg.start_rp,
      nutrients: cfg.start_nutrients,
      generations_cleared: 0,
      generation_points_total: 0,
      status: "active",
      end_reason: null,
      score: cultureValue(cfg.start),
      last_trial: null,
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
      throw conflict("the culture run is already complete");
    }
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}

function recomputeScore(run) {
  run.score = run.generation_points_total + cultureValue(run.culture.roles);
}

export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the culture run is already complete");
  const report = { generation: run.generation + 1, type: action.type, events: [] };

  if (action.type === "splice") {
    const gene = action.gene;
    if (!GENES[gene]) throw badRequest(`unknown gene ${gene}`);
    const levels = action.levels === undefined ? 1 : action.levels;
    if (!Number.isInteger(levels) || levels < 1 || levels > 100) {
      throw badRequest("splice levels must be an integer between 1 and 100");
    }
    const gate = canSplice(run.culture.genes, gene);
    if (!gate.ok) throw conflict(`cannot splice ${gene}: ${gate.reason}`);
    let cost = 0;
    const current = geneLevel(run.culture.genes, gene);
    for (let i = 1; i <= levels; i += 1) cost += current + i;
    if (run.research_points < cost) throw conflict("not enough research points");
    run.culture.genes[gene] = current + levels;
    run.research_points -= cost;
    report.events.push({ kind: "splice", gene, levels, level: run.culture.genes[gene], cost });
    recomputeScore(run);
    return report;
  }

  if (action.type === "culture") {
    const role = action.role;
    if (!ROLES[role]) throw badRequest(`unknown role ${role}`);
    const count = action.count;
    if (!Number.isInteger(count) || count < 1 || count > 100000) {
      throw badRequest("culture count must be an integer between 1 and 100000");
    }
    const cost = count * roleData(role).nutrient_cost;
    if (run.nutrients < cost) throw conflict("not enough nutrients");
    run.culture.roles[`${role}s`] += count;
    run.nutrients -= cost;
    report.events.push({ kind: "culture", role, count, cost, roles: { ...run.culture.roles } });
    recomputeScore(run);
    return report;
  }

  if (action.type === "advance") {
    const trial = run.roster[run.generation];
    const result = resolveTrial(run.culture, run.viability_hp, run.viability_max, trial, cfg);
    run.culture.roles = result.survivors;
    run.viability_hp = result.viability_hp;
    run.last_trial = { generation: run.generation + 1, archetype: trial.archetype, ...result };
    report.result = result;
    report.trial_archetype = trial.archetype;

    if (result.cleared) {
      run.generations_cleared += 1;
      const genPoints = cfg.score.generation_base + cfg.score.generation_grow * run.generation;
      run.generation_points_total += genPoints;
      report.generation_points = genPoints;
      const rp = rpIncome(run.culture, cfg);
      const nutrients = nutrientIncome(run.culture, cfg);
      run.research_points += rp;
      run.nutrients = settleNutrients(run.nutrients, nutrients, cfg);
      run.viability_hp = Math.min(run.viability_max, run.viability_hp + cfg.viability_regen);
      report.income = {
        research_points: rp,
        nutrients,
        nutrients_stored: run.nutrients,
        viability_hp: run.viability_hp,
      };
      report.events.push({ kind: "trial_survived", generation: run.generation + 1, points: genPoints });
      run.generation += 1;
      if (run.generation >= run.generations) {
        run.status = "complete";
        run.end_reason = "lineage_triumphant";
      }
    } else {
      run.status = "complete";
      run.end_reason = result.culture_collapsed ? "culture_collapsed" : "overrun";
      report.events.push({ kind: run.end_reason, generation: run.generation + 1 });
    }
    recomputeScore(run);
    return report;
  }

  throw conflict("unknown action type");
}
