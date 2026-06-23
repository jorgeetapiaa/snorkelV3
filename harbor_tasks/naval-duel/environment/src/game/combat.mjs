import { roll } from "../util/rng.mjs";
import { batteryData } from "./data/batteries.mjs";
import { shipData } from "./data/roster.mjs";
import { computeStats, damage, effectiveHelm, GAGE_HELM_BONUS } from "./stats.mjs";

const ACTOR_PLAYER = 1;
const ACTOR_OPP = 2;
const KIND_ACCURACY = 1;
const KIND_DAMAGE = 2;
const KIND_CRIT = 3;

export function makeShip(id, level, slot) {
  const entry = shipData(id);
  const stats = computeStats(entry, level);
  return {
    slot,
    id,
    name: entry.name,
    rate: entry.rate,
    specialty: entry.specialty,
    level,
    stats,
    max_hull: stats.hull,
    hull: stats.hull,
    max_crew: stats.crew,
    crew: stats.crew,
    batteries: entry.batteries.map((bid) => {
      const b = batteryData(bid);
      return { id: bid, shot: b.shot, power: b.power, accuracy: b.accuracy, crew_cost: b.crew_cost };
    }),
    braced: false,
    sunk: false,
    just_maneuvered: false,
  };
}

function side(actor) {
  return actor === ACTOR_PLAYER ? "player" : "opponent";
}

// Deterministic point estimate of a battery's damage against a defender, used by
// the enemy AI and by planners to compare options without consuming RNG. gage is
// true when the firing ship holds the weather gage; targetGage when the defender
// holds it.
export function estimateDamage(attacker, defender, battery, gage, targetGage) {
  const fatigued = attacker.crew < battery.crew_cost;
  const result = damage(attacker, defender, battery, 0.5, 1, {
    fatigued,
    braced: defender.braced,
    gage,
    targetGage,
  });
  return result.amount;
}

function cheapestCost(ship) {
  return ship.batteries.reduce((min, b) => Math.min(min, b.crew_cost), Infinity);
}

function bestBattery(ship, target, run, ownerSide) {
  const gage = run.gage === ownerSide;
  const targetSide = ownerSide === "player" ? "opponent" : "player";
  const targetGage = run.gage === targetSide;
  let best = 0;
  let bestDamage = -1;
  ship.batteries.forEach((battery, index) => {
    const est = estimateDamage(ship, target, battery, gage, targetGage);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return best;
}

// Enemy decision for a normal round: rally crew when short-handed, contest the
// weather gage when the player has seized it (but never two turns running, so it
// always returns to firing), otherwise fire the loadout with the highest
// estimated damage against the target, breaking ties by battery slot order.
// allowManeuver is false on turns where the player did not fire, so the enemy
// cannot snatch the gage back on the same turn the player took it.
export function opponentChoose(opponent, target, run, cfg, allowManeuver) {
  const braceFloor = Math.floor(opponent.max_crew * cfg.opponent_brace_fraction);
  if (opponent.crew < braceFloor && opponent.crew < cheapestCost(opponent)) {
    return { kind: "brace" };
  }
  if (
    allowManeuver &&
    run.gage === "player" &&
    !opponent.just_maneuvered &&
    opponent.crew >= cfg.maneuver_crew_cost
  ) {
    return { kind: "maneuver" };
  }
  return { kind: "fire", index: bestBattery(opponent, target, run, "opponent") };
}

function applyFire(run, attacker, defender, actor, ownerSide, batteryIndex, report) {
  const battery = attacker.batteries[batteryIndex];
  const fatigued = attacker.crew < battery.crew_cost;
  attacker.crew = Math.max(0, attacker.crew - battery.crew_cost);
  attacker.just_maneuvered = false;

  const acc = roll(run.seed, run.wave, run.turn, actor, KIND_ACCURACY);
  if (acc >= battery.accuracy / 100) {
    report.events.push({ actor, kind: "miss", battery: battery.id });
    return;
  }

  const randomRoll = roll(run.seed, run.wave, run.turn, actor, KIND_DAMAGE);
  const critRoll = roll(run.seed, run.wave, run.turn, actor, KIND_CRIT);
  const gage = run.gage === ownerSide;
  const targetSide = ownerSide === "player" ? "opponent" : "player";
  const targetGage = run.gage === targetSide;
  const dmg = damage(attacker, defender, battery, randomRoll, critRoll, {
    fatigued,
    braced: defender.braced,
    gage,
    targetGage,
  });
  defender.hull = Math.max(0, defender.hull - dmg.amount);
  report.events.push({
    actor,
    kind: "hit",
    battery: battery.id,
    shot: battery.shot,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    fatigued: dmg.fatigued,
    gage,
    target_hull: defender.hull,
  });
  if (defender.hull <= 0) defender.sunk = true;
}

function braceShip(run, cfg, ship, actor, report) {
  const regen = Math.floor(ship.max_crew * cfg.brace_regen_fraction);
  ship.crew = Math.min(ship.max_crew, ship.crew + regen);
  ship.braced = true;
  ship.just_maneuvered = false;
  report.events.push({ actor, kind: "brace", crew: ship.crew });
}

function maneuverShip(run, cfg, ship, actor, ownerSide, report) {
  ship.crew = Math.max(0, ship.crew - cfg.maneuver_crew_cost);
  ship.just_maneuvered = true;
  run.gage = ownerSide;
  report.events.push({ actor, kind: "maneuver", crew: ship.crew, gage: ownerSide });
}

function applyOpponentTurn(run, cfg, opponent, target, allowManeuver, report) {
  const choice = opponentChoose(opponent, target, run, cfg, allowManeuver);
  if (choice.kind === "brace") {
    braceShip(run, cfg, opponent, ACTOR_OPP, report);
    return;
  }
  if (choice.kind === "maneuver") {
    maneuverShip(run, cfg, opponent, ACTOR_OPP, "opponent", report);
    return;
  }
  if (target.sunk || target.hull <= 0) return;
  applyFire(run, opponent, target, ACTOR_OPP, "opponent", choice.index, report);
}

function firstSurvivor(squadron) {
  return squadron.findIndex((ship) => !ship.sunk && ship.hull > 0);
}

// Recovery between duels: surviving ships repair a fraction of maximum hull and
// re-crew to full. Sunk ships are not recovered.
function repairSquadron(run, cfg) {
  for (const ship of run.squadron) {
    if (ship.sunk || ship.hull <= 0) continue;
    ship.hull = Math.min(ship.max_hull, ship.hull + Math.floor(ship.max_hull * cfg.heal_fraction_between_duels));
    ship.crew = ship.max_crew;
    ship.braced = false;
    ship.just_maneuvered = false;
  }
}

// Advance to the next enemy after a sinking, or finish the run when the gauntlet
// is cleared. Returns the score earned from the sinking and clear bonus. A new
// duel starts with the weather gage neutral.
function advanceOpponent(run, cfg, report) {
  const defeated = run.opponent;
  run.defeated_count += 1;
  let earned = cfg.scoring.defeat_points + defeated.level * cfg.scoring.level_points;
  earned += cfg.scoring.clear_bonus * (run.wave + 1);
  report.events.push({ kind: "enemy_sunk", ship: defeated.id, duel: run.wave + 1 });

  run.wave += 1;
  if (run.wave >= run.opponents.length) {
    run.opponent = null;
    run.status = "complete";
    run.end_reason = "cleared_all_duels";
  } else {
    run.opponent = run.opponents[run.wave];
    run.gage = null;
    repairSquadron(run, cfg);
  }
  return earned;
}

// Resolve one decision. action is { type: "fire", index }, { type: "maneuver" },
// { type: "brace" }, or { type: "switch", index }. Mutates run, updates
// run.score, and returns a turn report. A forced switch (after a sinking) does
// not let the enemy fire.
export function resolveTurn(run, cfg, action) {
  const report = { duel: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;

  if (run.pending === "switch") {
    if (action.type !== "switch") {
      throw new Error("a sunk flagship must be replaced with a switch action");
    }
    run.active = action.index;
    run.pending = null;
    report.events.push({ kind: "forced_switch", to: run.squadron[run.active].id });
    report.score_delta = run.score - startScore;
    return report;
  }

  const opponent = run.opponent;
  const player = run.squadron[run.active];
  player.braced = false;
  opponent.braced = false;

  if (action.type === "switch") {
    run.active = action.index;
    const incoming = run.squadron[run.active];
    incoming.braced = false;
    report.events.push({ kind: "switch", to: incoming.id });
    const oppBattery = bestBattery(opponent, incoming, run, "opponent");
    applyFire(run, opponent, incoming, ACTOR_OPP, "opponent", oppBattery, report);
  } else if (action.type === "brace") {
    braceShip(run, cfg, player, ACTOR_PLAYER, report);
    applyOpponentTurn(run, cfg, opponent, player, false, report);
  } else if (action.type === "maneuver") {
    maneuverShip(run, cfg, player, ACTOR_PLAYER, "player", report);
    applyOpponentTurn(run, cfg, opponent, player, false, report);
  } else {
    const oppChoice = opponentChoose(opponent, player, run, cfg, true);
    const playerHelm = effectiveHelm(player) + (run.gage === "player" ? GAGE_HELM_BONUS : 0);
    const oppHelm = effectiveHelm(opponent) + (run.gage === "opponent" ? GAGE_HELM_BONUS : 0);
    const playerFaster = playerHelm >= oppHelm;
    const playerAct = () => {
      if (player.sunk || player.hull <= 0) return;
      if (opponent.sunk || opponent.hull <= 0) return;
      applyFire(run, player, opponent, ACTOR_PLAYER, "player", action.index, report);
    };
    const oppAct = () => {
      if (opponent.sunk || opponent.hull <= 0) return;
      if (oppChoice.kind === "brace") {
        braceShip(run, cfg, opponent, ACTOR_OPP, report);
        return;
      }
      if (oppChoice.kind === "maneuver") {
        maneuverShip(run, cfg, opponent, ACTOR_OPP, "opponent", report);
        return;
      }
      if (player.sunk || player.hull <= 0) return;
      applyFire(run, opponent, player, ACTOR_OPP, "opponent", oppChoice.index, report);
    };
    const order = playerFaster ? [playerAct, oppAct] : [oppAct, playerAct];
    order[0]();
    order[1]();
  }

  if (run.opponent && (run.opponent.sunk || run.opponent.hull <= 0)) {
    run.score += advanceOpponent(run, cfg, report);
  }

  if (run.status !== "complete") {
    const active = run.squadron[run.active];
    if (active.sunk || active.hull <= 0) {
      const next = firstSurvivor(run.squadron);
      if (next < 0) {
        run.status = "complete";
        run.end_reason = "squadron_sunk";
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

// End-of-run bonus for surviving ships and their leftover hull.
export function finalBonus(run, cfg) {
  let hullSum = 0;
  let survivors = 0;
  for (const ship of run.squadron) {
    if (!ship.sunk && ship.hull > 0) {
      survivors += 1;
      hullSum += ship.hull / ship.max_hull;
    }
  }
  return Math.round(survivors * cfg.scoring.survivor_bonus + hullSum * cfg.scoring.hull_bonus);
}
