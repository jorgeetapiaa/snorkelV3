import { roll } from "../util/rng.mjs";
import { formData } from "./data/forms.mjs";
import { duelistData } from "./data/roster.mjs";
import { STANCES, stanceParries } from "./data/stances.mjs";
import { computeStats, damage, effectiveTempo } from "./stats.mjs";

const ACTOR_PLAYER = 1;
const ACTOR_OPP = 2;
const KIND_ACCURACY = 1;
const KIND_DAMAGE = 2;
const KIND_CRIT = 3;
const RIPOSTE_OFFSET = 10;

export function makeDuelist(id, level, slot) {
  const entry = duelistData(id);
  const stats = computeStats(entry, level);
  return {
    slot,
    id,
    name: entry.name,
    school: entry.school,
    level,
    stats,
    max_hp: stats.vitality,
    hp: stats.vitality,
    max_ki: stats.ki,
    ki: stats.ki,
    stance: "mid",
    forms: entry.forms.map((fid) => {
      const f = formData(fid);
      return { id: fid, stance: f.stance, power: f.power, accuracy: f.accuracy, ki_cost: f.ki_cost };
    }),
    guarding: false,
    breathed: false,
    ko: false,
  };
}

// Deterministic point estimate of a form's damage against a defender committed to
// its current stance, used by the opponent AI and by planners to compare options
// without consuming RNG.
export function estimateDamage(attacker, defender, form) {
  const rushed = attacker.ki < form.ki_cost;
  return damage(attacker, defender, form, defender.stance, 0.5, 1, { rushed }).amount;
}

function cheapestCost(duelist) {
  return duelist.forms.reduce((min, f) => Math.min(min, f.ki_cost), Infinity);
}

// Best strike for a duelist against a target: the form with the highest estimated
// damage against the target's committed stance, breaking ties by form slot order.
function bestForm(attacker, target) {
  let best = 0;
  let bestDamage = -1;
  attacker.forms.forEach((form, index) => {
    const est = estimateDamage(attacker, target, form);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return best;
}

// Opponent decision for a normal round: breathe to recover when its ki is too low
// to strike, otherwise throw its best-estimated strike against the active duelist.
// The opponent does not guard or switch. Fully deterministic.
export function opponentChoose(opponent, target, cfg) {
  const breatheFloor = Math.floor(opponent.max_ki * cfg.opponent_breathe_fraction);
  if (opponent.ki < breatheFloor && opponent.ki < cheapestCost(opponent)) {
    return { kind: "breathe" };
  }
  return { kind: "strike", index: bestForm(opponent, target) };
}

function kiRegen(duelist, fraction) {
  const regen = Math.floor(duelist.max_ki * fraction);
  duelist.ki = Math.min(duelist.max_ki, duelist.ki + regen);
}

// Establish a duelist's posture for the round before any strike resolves: a strike
// commits the duelist to its form's stance, a guard raises a guard in the chosen
// stance and recovers ki, and a breathe recovers more ki but leaves no guard.
function establish(duelist, decl, cfg) {
  if (decl.kind === "strike") {
    duelist.stance = duelist.forms[decl.index].stance;
  } else if (decl.kind === "guard") {
    duelist.guarding = true;
    duelist.stance = STANCES[decl.index];
    kiRegen(duelist, cfg.guard_ki_regen_fraction);
  } else if (decl.kind === "breathe") {
    duelist.breathed = true;
    kiRegen(duelist, cfg.breathe_ki_regen_fraction);
  }
}

function strikeOptions(defender, cfg) {
  return {
    guardBlock: defender.guarding ? cfg.guard_block_mult : 1,
    openMult: defender.breathed ? cfg.open_mult : 1,
  };
}

function riposte(run, cfg, defender, attacker, defenderActor, report) {
  if (attacker.ko || attacker.hp <= 0) return;
  const form = defender.forms[bestForm(defender, attacker)];
  const acc = roll(run.seed, run.wave, run.turn, defenderActor, KIND_ACCURACY + RIPOSTE_OFFSET);
  if (acc >= form.accuracy / 100) {
    report.events.push({ actor: defenderActor, kind: "riposte_miss", form: form.id });
    return;
  }
  const randomRoll = roll(run.seed, run.wave, run.turn, defenderActor, KIND_DAMAGE + RIPOSTE_OFFSET);
  const critRoll = roll(run.seed, run.wave, run.turn, defenderActor, KIND_CRIT + RIPOSTE_OFFSET);
  const dmg = damage(defender, attacker, form, attacker.stance, randomRoll, critRoll, { bonus: cfg.riposte_mult });
  attacker.hp = Math.max(0, attacker.hp - dmg.amount);
  report.events.push({
    actor: defenderActor,
    kind: "riposte",
    form: form.id,
    stance: form.stance,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    target_hp: attacker.hp,
  });
  if (attacker.hp <= 0) attacker.ko = true;
}

function applyStrike(run, cfg, attacker, defender, actor, formIndex, report) {
  const form = attacker.forms[formIndex];
  const rushed = attacker.ki < form.ki_cost;
  attacker.ki = Math.max(0, attacker.ki - form.ki_cost);
  attacker.stance = form.stance;

  const acc = roll(run.seed, run.wave, run.turn, actor, KIND_ACCURACY);
  if (acc >= form.accuracy / 100) {
    report.events.push({ actor, kind: "miss", form: form.id, stance: form.stance });
    return;
  }

  const opts = strikeOptions(defender, cfg);
  const randomRoll = roll(run.seed, run.wave, run.turn, actor, KIND_DAMAGE);
  const critRoll = roll(run.seed, run.wave, run.turn, actor, KIND_CRIT);
  const dmg = damage(attacker, defender, form, defender.stance, randomRoll, critRoll, { rushed, ...opts });
  defender.hp = Math.max(0, defender.hp - dmg.amount);
  const parried = defender.guarding && defender.hp > 0 && stanceParries(defender.stance, form.stance);
  report.events.push({
    actor,
    kind: "hit",
    form: form.id,
    stance: form.stance,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    rushed: dmg.rushed,
    parried,
    target_hp: defender.hp,
  });
  if (defender.hp <= 0) {
    defender.ko = true;
    return;
  }
  if (parried) {
    const defenderActor = actor === ACTOR_PLAYER ? ACTOR_OPP : ACTOR_PLAYER;
    riposte(run, cfg, defender, attacker, defenderActor, report);
  }
}

function firstSurvivor(dojo) {
  return dojo.findIndex((duelist) => !duelist.ko && duelist.hp > 0);
}

// Recovery between duels: surviving dojo members regain a fraction of maximum
// vitality, refill ki to full, and reset to the mid stance. Defeated members are
// not revived.
function healDojo(run, cfg) {
  for (const duelist of run.dojo) {
    if (duelist.ko || duelist.hp <= 0) continue;
    duelist.hp = Math.min(duelist.max_hp, duelist.hp + Math.floor(duelist.max_hp * cfg.heal_fraction_between_duels));
    duelist.ki = duelist.max_ki;
    duelist.stance = "mid";
    duelist.guarding = false;
    duelist.breathed = false;
  }
}

// Advance to the next challenger after a defeat, or finish the run when the
// gauntlet is cleared. Returns the score earned from the defeat and clear bonus.
function advanceOpponent(run, cfg, report) {
  const defeated = run.opponent;
  run.defeated_count += 1;
  let earned = cfg.scoring.defeat_points + defeated.level * cfg.scoring.level_points;
  earned += cfg.scoring.clear_bonus * (run.wave + 1);
  report.events.push({ kind: "opponent_defeated", duelist: defeated.id, duel: run.wave + 1 });

  run.wave += 1;
  if (run.wave >= run.opponents.length) {
    run.opponent = null;
    run.status = "complete";
    run.end_reason = "cleared_all_duels";
  } else {
    run.opponent = run.opponents[run.wave];
    healDojo(run, cfg);
  }
  return earned;
}

// Resolve one decision. action is { type: "strike", index }, { type: "guard",
// index }, { type: "breathe" }, or { type: "switch", index }. Mutates run, updates
// run.score, and returns a turn report. A forced switch (after a defeat) does not
// let the opponent act.
export function resolveTurn(run, cfg, action) {
  const report = { duel: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;

  if (run.pending === "switch") {
    if (action.type !== "switch") {
      throw new Error("a defeated duelist must be replaced with a switch action");
    }
    run.active = action.index;
    run.pending = null;
    const incoming = run.dojo[run.active];
    incoming.guarding = false;
    incoming.breathed = false;
    report.events.push({ kind: "forced_switch", to: incoming.id });
    report.score_delta = run.score - startScore;
    return report;
  }

  const opponent = run.opponent;
  const player = run.dojo[run.active];
  player.guarding = false;
  player.breathed = false;
  opponent.guarding = false;
  opponent.breathed = false;

  if (action.type === "switch") {
    run.active = action.index;
    const incoming = run.dojo[run.active];
    incoming.guarding = false;
    incoming.breathed = false;
    report.events.push({ kind: "switch", to: incoming.id });
    const oppForm = bestForm(opponent, incoming);
    opponent.stance = opponent.forms[oppForm].stance;
    applyStrike(run, cfg, opponent, incoming, ACTOR_OPP, oppForm, report);
  } else {
    const oppChoice = opponentChoose(opponent, player, cfg);
    const playerDecl =
      action.type === "strike"
        ? { kind: "strike", index: action.index }
        : action.type === "guard"
          ? { kind: "guard", index: action.index }
          : { kind: "breathe" };
    establish(player, playerDecl, cfg);
    establish(opponent, oppChoice, cfg);

    const playerFaster = effectiveTempo(player) >= effectiveTempo(opponent);
    const playerAct = () => {
      if (player.ko || player.hp <= 0 || opponent.ko || opponent.hp <= 0) return;
      if (playerDecl.kind === "strike") applyStrike(run, cfg, player, opponent, ACTOR_PLAYER, playerDecl.index, report);
    };
    const oppAct = () => {
      if (opponent.ko || opponent.hp <= 0 || player.ko || player.hp <= 0) return;
      if (oppChoice.kind === "strike") applyStrike(run, cfg, opponent, player, ACTOR_OPP, oppChoice.index, report);
    };
    const order = playerFaster ? [playerAct, oppAct] : [oppAct, playerAct];
    order[0]();
    order[1]();
  }

  if (run.opponent && (run.opponent.ko || run.opponent.hp <= 0)) {
    run.score += advanceOpponent(run, cfg, report);
  }

  if (run.status !== "complete") {
    const active = run.dojo[run.active];
    if (active.ko || active.hp <= 0) {
      const next = firstSurvivor(run.dojo);
      if (next < 0) {
        run.status = "complete";
        run.end_reason = "dojo_defeated";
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

// End-of-run bonus for surviving dojo members and their leftover vitality.
export function finalBonus(run, cfg) {
  let hpSum = 0;
  let survivors = 0;
  for (const duelist of run.dojo) {
    if (!duelist.ko && duelist.hp > 0) {
      survivors += 1;
      hpSum += duelist.hp / duelist.max_hp;
    }
  }
  return Math.round(survivors * cfg.scoring.survivor_bonus + hpSum * cfg.scoring.hp_bonus);
}
