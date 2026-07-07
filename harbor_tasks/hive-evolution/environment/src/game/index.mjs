import { badRequest, conflict } from "../http/errors.mjs";
import { resolveWave } from "./combat.mjs";
import { CASTES, casteData, swarmValue } from "./data/castes.mjs";
import { generateWave } from "./data/enemies.mjs";
import { TRAITS, canRaise, raiseCost, traitLevel } from "./data/traits.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic campaign for a level and seed: the full ordered roster of
// enemy waves the hive will face. Every wave is generated from the seed and its
// index, so the whole campaign is fixed and foreseeable from the seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const roster = [];
  for (let index = 0; index < cfg.waves; index += 1) {
    roster.push(generateWave(cfg, numericSeed, index));
  }
  return { cfg, waves: cfg.waves, roster };
}

export function mpIncome(swarm, cfg) {
  return cfg.income.mp_base + Math.floor(cfg.income.mp_k * Math.sqrt(swarm.castes.workers));
}

export function larvaeIncome(swarm, cfg) {
  return cfg.income.larvae_base + cfg.income.larvae_per_queen * swarm.castes.queens;
}

export class HiveEvolutionGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, waves, roster } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      waves,
      roster,
      wave: 0,
      swarm: { castes: { ...cfg.start }, traits: {} },
      mutation_points: cfg.start_mp,
      larvae: cfg.start_larvae,
      waves_cleared: 0,
      wave_points_total: 0,
      status: "active",
      end_reason: null,
      score: swarmValue(cfg.start),
      last_wave: null,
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
      throw conflict("the campaign is already complete");
    }
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}

function recomputeScore(run) {
  run.score = run.wave_points_total + swarmValue(run.swarm.castes);
}

// Resolve one decision. action is one of:
//   { type: "mutate", trait, levels }  spend mutation points to raise a trait
//   { type: "assign", caste, count }   spend larvae to add units to a caste
//   { type: "advance" }                fight the current wave
// Mutates run and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the campaign is already complete");
  const report = { wave: run.wave + 1, type: action.type, events: [] };

  if (action.type === "mutate") {
    const trait = action.trait;
    if (!TRAITS[trait]) throw badRequest(`unknown trait ${trait}`);
    const levels = action.levels === undefined ? 1 : action.levels;
    if (!Number.isInteger(levels) || levels < 1 || levels > 100) {
      throw badRequest("mutate levels must be an integer between 1 and 100");
    }
    const gate = canRaise(run.swarm.traits, trait);
    if (!gate.ok) throw conflict(`cannot raise ${trait}: ${gate.reason}`);
    let cost = 0;
    const current = traitLevel(run.swarm.traits, trait);
    for (let i = 1; i <= levels; i += 1) cost += current + i;
    if (run.mutation_points < cost) throw conflict("not enough mutation points");
    run.swarm.traits[trait] = current + levels;
    run.mutation_points -= cost;
    report.events.push({ kind: "mutate", trait, levels, level: run.swarm.traits[trait], cost });
    recomputeScore(run);
    return report;
  }

  if (action.type === "assign") {
    const caste = action.caste;
    if (!CASTES[caste]) throw badRequest(`unknown caste ${caste}`);
    const count = action.count;
    if (!Number.isInteger(count) || count < 1 || count > 100000) {
      throw badRequest("assign count must be an integer between 1 and 100000");
    }
    const cost = count * casteData(caste).larvae_cost;
    if (run.larvae < cost) throw conflict("not enough larvae");
    run.swarm.castes[`${caste}s`] += count;
    run.larvae -= cost;
    report.events.push({ kind: "assign", caste, count, cost, castes: { ...run.swarm.castes } });
    recomputeScore(run);
    return report;
  }

  if (action.type === "advance") {
    const wave = run.roster[run.wave];
    const result = resolveWave(run.swarm, wave, cfg);
    run.swarm.castes = result.survivors;
    run.last_wave = { wave: run.wave + 1, archetype: wave.archetype, ...result };
    report.result = result;
    report.wave_archetype = wave.archetype;

    if (result.cleared) {
      run.waves_cleared += 1;
      const wavePoints = cfg.score.wave_base + cfg.score.wave_grow * run.wave;
      run.wave_points_total += wavePoints;
      report.wave_points = wavePoints;
      const mp = mpIncome(run.swarm, cfg);
      const larvae = larvaeIncome(run.swarm, cfg);
      run.mutation_points += mp;
      run.larvae += larvae;
      report.income = { mutation_points: mp, larvae };
      report.events.push({ kind: "wave_cleared", wave: run.wave + 1, points: wavePoints });
      run.wave += 1;
      if (run.wave >= run.waves) {
        run.status = "complete";
        run.end_reason = "swarm_triumphant";
      }
    } else {
      run.status = "complete";
      run.end_reason = "overrun";
      report.events.push({ kind: "overrun", wave: run.wave + 1 });
    }
    recomputeScore(run);
    return report;
  }

  throw conflict("unknown action type");
}
