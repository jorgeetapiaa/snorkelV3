import { roll } from "../util/rng.mjs";
import { bladeData } from "./data/blades.mjs";
import { fencerData } from "./data/roster.mjs";
import { stanceReads } from "./data/lines.mjs";
import { computeStats, damage, effectiveTempo } from "./stats.mjs";

const ACTOR_PLAYER = 1;
const ACTOR_OPP = 2;
const KIND_ACCURACY = 1;
const KIND_DAMAGE = 2;
const KIND_CRIT = 3;

// Parry action index maps to one of the three defensive stances.
export const PARRY_STANCES = ["quarte", "sixte", "octave"];

export function makeFencer(id, level, slot) {
  const entry = fencerData(id);
  const stats = computeStats(entry, level);
  return {
    slot,
    id,
    name: entry.name,
    stance: entry.stance,
    signature: entry.signature,
    level,
    stats,
    max_hp: stats.vitality,
    hp: stats.vitality,
    max_composure: stats.composure,
    composure: stats.composure,
    blades: entry.blades.map((bid) => {
      const b = bladeData(bid);
      return { id: bid, line: b.line, power: b.power, accuracy: b.accuracy, effort_cost: b.effort_cost };
    }),
    guarding: false,
    riposte: false,
    ko: false,
  };
}

// Deterministic point estimate of a blade action's damage against a defender,
// used by the opponent AI and by planners to compare options without consuming
// RNG.
export function estimateDamage(attacker, defender, blade) {
  const fatigued = attacker.composure < blade.effort_cost;
  const result = damage(attacker, defender, blade, 0.5, 1, { fatigued, guarding: defender.guarding });
  return result.amount;
}

function cheapestCost(fencer) {
  return fencer.blades.reduce((min, b) => Math.min(min, b.effort_cost), Infinity);
}

function bestLungeIndex(attacker, target) {
  let best = 0;
  let bestDamage = -1;
  attacker.blades.forEach((blade, index) => {
    const est = estimateDamage(attacker, target, blade);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return best;
}

// Opponent decision for a normal exchange: parry to recover when winded,
// otherwise lunge with the highest estimated damage against the target, breaking
// ties by blade slot order. Fully deterministic. The opponent never switches.
export function opponentChoose(opponent, target, cfg) {
  const parryFloor = Math.floor(opponent.max_composure * cfg.opponent_parry_fraction);
  if (opponent.composure < parryFloor && opponent.composure < cheapestCost(opponent)) {
    return { kind: "parry", index: PARRY_STANCES.indexOf(opponent.stance) };
  }
  return { kind: "lunge", index: bestLungeIndex(opponent, target) };
}

// Opponent lunge choice used when the player switches: the highest estimated
// damage blade against the incoming fencer.
function opponentBestBlade(opponent, target) {
  return bestLungeIndex(opponent, target);
}

function spendEffort(attacker, bladeIndex) {
  const blade = attacker.blades[bladeIndex];
  const fatigued = attacker.composure < blade.effort_cost;
  attacker.composure = Math.max(0, attacker.composure - blade.effort_cost);
  return { blade, fatigued };
}

// Resolve a landing lunge: spend composure, roll accuracy, and on a hit apply
// deterministic damage against the defender's current guard state.
function applyLunge(run, attacker, defender, actor, bladeIndex, useRiposte, report) {
  const { blade, fatigued } = spendEffort(attacker, bladeIndex);
  const acc = roll(run.seed, run.wave, run.turn, actor, KIND_ACCURACY);
  if (acc >= blade.accuracy / 100) {
    report.events.push({ actor, kind: "miss", blade: blade.id });
    return;
  }
  const randomRoll = roll(run.seed, run.wave, run.turn, actor, KIND_DAMAGE);
  const critRoll = roll(run.seed, run.wave, run.turn, actor, KIND_CRIT);
  const dmg = damage(attacker, defender, blade, randomRoll, critRoll, {
    fatigued,
    guarding: defender.guarding,
    riposte: useRiposte,
  });
  defender.hp = Math.max(0, defender.hp - dmg.amount);
  report.events.push({
    actor,
    kind: "hit",
    blade: blade.id,
    line: blade.line,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    fatigued: dmg.fatigued,
    riposte: !!useRiposte,
    target_hp: defender.hp,
  });
  if (defender.hp <= 0) defender.ko = true;
}

// A lunge that a correct parry read catches: the attacker still spends composure
// but the touch is negated entirely.
function negateLunge(attacker, actor, bladeIndex, report, byActor) {
  const { blade } = spendEffort(attacker, bladeIndex);
  report.events.push({ actor, kind: "parried", blade: blade.id, line: blade.line, by: byActor });
}

// Parry recovery: regain a fraction of maximum composure and guard for the round.
function parryRecover(run, cfg, fencer, actor, stance, report) {
  const regen = Math.floor(fencer.max_composure * cfg.parry_regen_fraction);
  fencer.composure = Math.min(fencer.max_composure, fencer.composure + regen);
  fencer.guarding = true;
  report.events.push({ actor, kind: "parry", stance, composure: fencer.composure });
}

function firstSurvivor(squad) {
  return squad.findIndex((fencer) => !fencer.ko && fencer.hp > 0);
}

// Recovery between bouts: surviving squad members regain a fraction of maximum
// vitality and refill composure to full. Fallen members are not revived.
function healSquad(run, cfg) {
  for (const fencer of run.squad) {
    if (fencer.ko || fencer.hp <= 0) continue;
    fencer.hp = Math.min(fencer.max_hp, fencer.hp + Math.floor(fencer.max_hp * cfg.heal_fraction_between_bouts));
    fencer.composure = fencer.max_composure;
    fencer.guarding = false;
    fencer.riposte = false;
  }
}

// Advance to the next opponent after a fall, or finish the run when the gauntlet
// is cleared. Returns the score earned from the touch and clear bonus.
function advanceOpponent(run, cfg, report) {
  const defeated = run.opponent;
  run.defeated_count += 1;
  let earned = cfg.scoring.defeat_points + defeated.level * cfg.scoring.level_points;
  earned += cfg.scoring.clear_bonus * (run.wave + 1);
  report.events.push({ kind: "opponent_defeated", fencer: defeated.id, bout: run.wave + 1 });

  run.wave += 1;
  if (run.wave >= run.opponents.length) {
    run.opponent = null;
    run.status = "complete";
    run.end_reason = "cleared_all_bouts";
  } else {
    run.opponent = run.opponents[run.wave];
    healSquad(run, cfg);
  }
  return earned;
}

// Resolve one decision. action is { type: "lunge", index }, { type: "parry",
// index } (index selects the parry stance), or { type: "switch", index }.
// Mutates run, updates run.score, and returns an exchange report. A forced
// switch (after a fall) does not let the opponent act.
export function resolveTurn(run, cfg, action) {
  const report = { bout: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;

  if (run.pending === "switch") {
    if (action.type !== "switch") {
      throw new Error("a fallen fencer must be replaced with a switch action");
    }
    run.active = action.index;
    const incoming = run.squad[run.active];
    incoming.guarding = false;
    incoming.riposte = false;
    run.pending = null;
    report.events.push({ kind: "forced_switch", to: incoming.id });
    report.score_delta = run.score - startScore;
    return report;
  }

  const opponent = run.opponent;
  const player = run.squad[run.active];
  player.guarding = false;
  opponent.guarding = false;

  if (action.type === "switch") {
    run.active = action.index;
    const incoming = run.squad[run.active];
    incoming.guarding = false;
    incoming.riposte = false;
    report.events.push({ kind: "switch", to: incoming.id });
    const oppBlade = opponentBestBlade(opponent, incoming);
    applyLunge(run, opponent, incoming, ACTOR_OPP, oppBlade, opponent.riposte, report);
    opponent.riposte = false;
  } else if (action.type === "parry") {
    const stance = PARRY_STANCES[action.index];
    parryRecover(run, cfg, player, ACTOR_PLAYER, stance, report);
    const oppChoice = opponentChoose(opponent, player, cfg);
    if (oppChoice.kind === "parry") {
      parryRecover(run, cfg, opponent, ACTOR_OPP, opponent.stance, report);
    } else {
      const oppBlade = opponent.blades[oppChoice.index];
      if (stanceReads(stance, oppBlade.line)) {
        negateLunge(opponent, ACTOR_OPP, oppChoice.index, report, ACTOR_PLAYER);
        opponent.riposte = false;
        player.riposte = true;
        report.events.push({ actor: ACTOR_PLAYER, kind: "riposte_earned", stance });
      } else {
        applyLunge(run, opponent, player, ACTOR_OPP, oppChoice.index, opponent.riposte, report);
        opponent.riposte = false;
      }
    }
  } else {
    const oppChoice = opponentChoose(opponent, player, cfg);
    if (oppChoice.kind === "parry") {
      const oppStance = opponent.stance;
      parryRecover(run, cfg, opponent, ACTOR_OPP, oppStance, report);
      const playerBlade = player.blades[action.index];
      if (stanceReads(oppStance, playerBlade.line)) {
        negateLunge(player, ACTOR_PLAYER, action.index, report, ACTOR_OPP);
        player.riposte = false;
        opponent.riposte = true;
        report.events.push({ actor: ACTOR_OPP, kind: "riposte_earned", stance: oppStance });
      } else {
        applyLunge(run, player, opponent, ACTOR_PLAYER, action.index, player.riposte, report);
        player.riposte = false;
      }
    } else {
      const playerHasRiposte = player.riposte;
      const oppHasRiposte = opponent.riposte;
      let playerFaster;
      if (playerHasRiposte) playerFaster = true;
      else if (oppHasRiposte) playerFaster = false;
      else playerFaster = effectiveTempo(player) >= effectiveTempo(opponent);
      const playerAct = () => {
        if (player.ko || player.hp <= 0) return;
        if (opponent.ko || opponent.hp <= 0) return;
        applyLunge(run, player, opponent, ACTOR_PLAYER, action.index, playerHasRiposte, report);
        player.riposte = false;
      };
      const oppAct = () => {
        if (opponent.ko || opponent.hp <= 0) return;
        if (player.ko || player.hp <= 0) return;
        applyLunge(run, opponent, player, ACTOR_OPP, oppChoice.index, oppHasRiposte, report);
        opponent.riposte = false;
      };
      const order = playerFaster ? [playerAct, oppAct] : [oppAct, playerAct];
      order[0]();
      order[1]();
    }
  }

  if (run.opponent && (run.opponent.ko || run.opponent.hp <= 0)) {
    run.score += advanceOpponent(run, cfg, report);
  }

  if (run.status !== "complete") {
    const active = run.squad[run.active];
    if (active.ko || active.hp <= 0) {
      const next = firstSurvivor(run.squad);
      if (next < 0) {
        run.status = "complete";
        run.end_reason = "squad_defeated";
      } else {
        run.pending = "switch";
      }
    }
  }

  run.turn += 1;
  if (run.status === "complete") {
    run.score += finalBonus(run, cfg);
  }
  report.score_delta = run.score - startScore;
  return report;
}

// End-of-run bonus for surviving squad members and their leftover vitality.
export function finalBonus(run, cfg) {
  let hpSum = 0;
  let survivors = 0;
  for (const fencer of run.squad) {
    if (!fencer.ko && fencer.hp > 0) {
      survivors += 1;
      hpSum += fencer.hp / fencer.max_hp;
    }
  }
  return Math.round(survivors * cfg.scoring.survivor_bonus + hpSum * cfg.scoring.hp_bonus);
}
