import { conflict } from "../http/errors.mjs";
import { generateChallenger } from "./data/challengers.mjs";
import { simulateDuel } from "./duel.mjs";
import { validateBook } from "./forge.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic gauntlet for a level and seed: the full ordered roster of
// challengers the mage will face. Each challenger is generated from the seed and
// its bout index, so the whole gauntlet is fixed and foreseeable from the seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const challengers = [];
  for (let index = 0; index < cfg.bouts; index += 1) {
    challengers.push(generateChallenger(cfg, numericSeed, index));
  }
  return { cfg, bouts: cfg.bouts, challengers };
}

export class SpellForgeGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, bouts, challengers } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      bouts,
      challengers,
      bout: 0,
      mage_hp: cfg.mage.hp_max,
      mage_hp_max: cfg.mage.hp_max,
      pending_book: null,
      defeated: 0,
      bounty_total: 0,
      rounds_total: 0,
      status: "active",
      end_reason: null,
      score: cfg.mage.hp_max,
      last_duel: null,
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
      throw conflict("the gauntlet is already complete");
    }
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}

function recomputeScore(run) {
  run.score = run.bounty_total + Math.max(0, Math.floor(run.mage_hp));
}

// Resolve one decision. action is one of:
//   { type: "forge", book: [...] }  set the spellbook for the upcoming bout
//   { type: "duel" }                auto-resolve the current bout with the book
// Mutates run and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the gauntlet is already complete");
  const report = { bout: run.bout + 1, type: action.type, events: [] };

  if (action.type === "forge") {
    run.pending_book = validateBook(action.book, cfg);
    report.book = run.pending_book;
    report.events.push({ kind: "forge", spells: run.pending_book.length });
    recomputeScore(run);
    return report;
  }

  if (action.type === "duel") {
    if (!run.pending_book) throw conflict("forge a spellbook before dueling");
    const challenger = run.challengers[run.bout];
    const outcome = simulateDuel(run.mage_hp, challenger, run.pending_book, cfg);
    run.mage_hp = outcome.mage_hp;
    run.rounds_total += outcome.rounds;
    run.last_duel = { bout: run.bout + 1, challenger: challenger.name, ...outcome };
    report.outcome = outcome;
    report.challenger = challenger.name;

    if (outcome.win) {
      run.defeated += 1;
      run.bounty_total += challenger.bounty;
      report.bounty = challenger.bounty;
      report.events.push({ kind: "victory", challenger: challenger.name, rounds: outcome.rounds });
      run.bout += 1;
      if (run.bout >= run.bouts) {
        run.status = "complete";
        run.end_reason = "gauntlet_cleared";
      } else {
        const heal = Math.floor(run.mage_hp_max * cfg.recover_fraction);
        run.mage_hp = Math.min(run.mage_hp_max, run.mage_hp + heal);
        report.recovered = heal;
        report.events.push({ kind: "recover", amount: heal, mage_hp: run.mage_hp });
      }
    } else {
      run.status = "complete";
      run.end_reason = outcome.timeout ? "stalled" : "defeated";
      report.events.push({ kind: "defeat", challenger: challenger.name, reason: run.end_reason });
    }
    recomputeScore(run);
    return report;
  }

  throw conflict("unknown action type");
}
