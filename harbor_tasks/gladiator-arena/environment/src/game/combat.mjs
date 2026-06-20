import { roll } from "../util/rng.mjs";
import { techniqueData } from "./data/techniques.mjs";
import { gladiatorData } from "./data/roster.mjs";
import { computeStats, damage, effectiveSpeed } from "./stats.mjs";

const ACTOR_PLAYER = 1;
const ACTOR_OPP = 2;
const KIND_ACCURACY = 1;
const KIND_DAMAGE = 2;
const KIND_CRIT = 3;

export function makeFighter(id, level, slot) {
  const entry = gladiatorData(id);
  const stats = computeStats(entry, level);
  return {
    slot,
    id,
    name: entry.name,
    armor: entry.armor,
    signature: entry.signature,
    level,
    stats,
    max_hp: stats.vigor,
    hp: stats.vigor,
    max_stamina: stats.stamina,
    stamina: stats.stamina,
    techniques: entry.techniques.map((tid) => {
      const t = techniqueData(tid);
      return { id: tid, weapon: t.weapon, power: t.power, accuracy: t.accuracy, stamina_cost: t.stamina_cost };
    }),
    braced: false,
    ko: false,
  };
}

// Deterministic point estimate of a technique's damage against a defender, used
// by the opponent AI and by planners to compare options without consuming RNG.
export function estimateDamage(attacker, defender, technique) {
  const fatigued = attacker.stamina < technique.stamina_cost;
  const result = damage(attacker, defender, technique, 0.5, 1, { fatigued, braced: defender.braced });
  return result.amount;
}

function cheapestCost(fighter) {
  return fighter.techniques.reduce((min, t) => Math.min(min, t.stamina_cost), Infinity);
}

// Opponent decision for a normal round: brace to recover when winded, otherwise
// throw the technique with the highest estimated damage against the target,
// breaking ties by technique slot order. Fully deterministic.
export function opponentChoose(opponent, target, cfg) {
  const braceFloor = Math.floor(opponent.max_stamina * cfg.opponent_brace_fraction);
  if (opponent.stamina < braceFloor && opponent.stamina < cheapestCost(opponent)) {
    return { kind: "brace" };
  }
  let best = 0;
  let bestDamage = -1;
  opponent.techniques.forEach((technique, index) => {
    const est = estimateDamage(opponent, target, technique);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return { kind: "attack", index: best };
}

// Opponent technique-only choice (used when the player switches): always the
// highest estimated damage technique against the target.
function opponentBestTechnique(opponent, target) {
  let best = 0;
  let bestDamage = -1;
  opponent.techniques.forEach((technique, index) => {
    const est = estimateDamage(opponent, target, technique);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return best;
}

function applyTechnique(run, attacker, defender, actor, techniqueIndex, report) {
  const technique = attacker.techniques[techniqueIndex];
  const fatigued = attacker.stamina < technique.stamina_cost;
  attacker.stamina = Math.max(0, attacker.stamina - technique.stamina_cost);

  const acc = roll(run.seed, run.wave, run.turn, actor, KIND_ACCURACY);
  if (acc >= technique.accuracy / 100) {
    report.events.push({ actor, kind: "miss", technique: technique.id });
    return;
  }

  const randomRoll = roll(run.seed, run.wave, run.turn, actor, KIND_DAMAGE);
  const critRoll = roll(run.seed, run.wave, run.turn, actor, KIND_CRIT);
  const dmg = damage(attacker, defender, technique, randomRoll, critRoll, { fatigued, braced: defender.braced });
  defender.hp = Math.max(0, defender.hp - dmg.amount);
  report.events.push({
    actor,
    kind: "hit",
    technique: technique.id,
    weapon: technique.weapon,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    fatigued: dmg.fatigued,
    target_hp: defender.hp,
  });
  if (defender.hp <= 0) defender.ko = true;
}

function braceFighter(run, cfg, fighter, actor, report) {
  const regen = Math.floor(fighter.max_stamina * cfg.brace_regen_fraction);
  fighter.stamina = Math.min(fighter.max_stamina, fighter.stamina + regen);
  fighter.braced = true;
  report.events.push({ actor, kind: "brace", stamina: fighter.stamina });
}

function firstSurvivor(troupe) {
  return troupe.findIndex((fighter) => !fighter.ko && fighter.hp > 0);
}

// Recovery between bouts: surviving troupe members regain a fraction of maximum
// vigor and refill stamina to full. KO'd members are not revived.
function healTroupe(run, cfg) {
  for (const fighter of run.troupe) {
    if (fighter.ko || fighter.hp <= 0) continue;
    fighter.hp = Math.min(fighter.max_hp, fighter.hp + Math.floor(fighter.max_hp * cfg.heal_fraction_between_bouts));
    fighter.stamina = fighter.max_stamina;
    fighter.braced = false;
  }
}

// Advance to the next opponent after a knockout, or finish the run when the
// gauntlet is cleared. Returns the score earned from the knockout and clear bonus.
function advanceOpponent(run, cfg, report) {
  const defeated = run.opponent;
  run.defeated_count += 1;
  let earned = cfg.scoring.defeat_points + defeated.level * cfg.scoring.level_points;
  earned += cfg.scoring.clear_bonus * (run.wave + 1);
  report.events.push({ kind: "opponent_defeated", gladiator: defeated.id, bout: run.wave + 1 });

  run.wave += 1;
  if (run.wave >= run.opponents.length) {
    run.opponent = null;
    run.status = "complete";
    run.end_reason = "cleared_all_bouts";
  } else {
    run.opponent = run.opponents[run.wave];
    healTroupe(run, cfg);
  }
  return earned;
}

// Resolve one decision. action is { type: "attack", index }, { type: "brace" },
// or { type: "switch", index }. Mutates run, updates run.score, and returns a
// turn report. A forced switch (after a KO) does not let the opponent act.
export function resolveTurn(run, cfg, action) {
  const report = { bout: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;

  if (run.pending === "switch") {
    if (action.type !== "switch") {
      throw new Error("a knocked-out gladiator must be replaced with a switch action");
    }
    run.active = action.index;
    run.pending = null;
    report.events.push({ kind: "forced_switch", to: run.troupe[run.active].id });
    report.score_delta = run.score - startScore;
    return report;
  }

  const opponent = run.opponent;
  const player = run.troupe[run.active];
  player.braced = false;
  opponent.braced = false;

  if (action.type === "switch") {
    run.active = action.index;
    const incoming = run.troupe[run.active];
    incoming.braced = false;
    report.events.push({ kind: "switch", to: incoming.id });
    const oppTechnique = opponentBestTechnique(opponent, incoming);
    applyTechnique(run, opponent, incoming, ACTOR_OPP, oppTechnique, report);
  } else if (action.type === "brace") {
    braceFighter(run, cfg, player, ACTOR_PLAYER, report);
    const oppChoice = opponentChoose(opponent, player, cfg);
    if (oppChoice.kind === "brace") {
      braceFighter(run, cfg, opponent, ACTOR_OPP, report);
    } else {
      applyTechnique(run, opponent, player, ACTOR_OPP, oppChoice.index, report);
    }
  } else {
    const oppChoice = opponentChoose(opponent, player, cfg);
    const playerFaster = effectiveSpeed(player) >= effectiveSpeed(opponent);
    const playerAct = () => {
      if (player.ko || player.hp <= 0) return;
      if (opponent.ko || opponent.hp <= 0) return;
      applyTechnique(run, player, opponent, ACTOR_PLAYER, action.index, report);
    };
    const oppAct = () => {
      if (opponent.ko || opponent.hp <= 0) return;
      if (oppChoice.kind === "brace") {
        braceFighter(run, cfg, opponent, ACTOR_OPP, report);
        return;
      }
      if (player.ko || player.hp <= 0) return;
      applyTechnique(run, opponent, player, ACTOR_OPP, oppChoice.index, report);
    };
    const order = playerFaster ? [playerAct, oppAct] : [oppAct, playerAct];
    order[0]();
    order[1]();
  }

  if (run.opponent && (run.opponent.ko || run.opponent.hp <= 0)) {
    run.score += advanceOpponent(run, cfg, report);
  }

  if (run.status !== "complete") {
    const active = run.troupe[run.active];
    if (active.ko || active.hp <= 0) {
      const next = firstSurvivor(run.troupe);
      if (next < 0) {
        run.status = "complete";
        run.end_reason = "troupe_defeated";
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

// End-of-run bonus for surviving troupe members and their leftover vigor.
export function finalBonus(run, cfg) {
  let hpSum = 0;
  let survivors = 0;
  for (const fighter of run.troupe) {
    if (!fighter.ko && fighter.hp > 0) {
      survivors += 1;
      hpSum += fighter.hp / fighter.max_hp;
    }
  }
  return Math.round(survivors * cfg.scoring.survivor_bonus + hpSum * cfg.scoring.hp_bonus);
}
