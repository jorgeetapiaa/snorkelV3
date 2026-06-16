import { roll } from "../util/rng.mjs";
import { moveData } from "./data/moves.mjs";
import { speciesData } from "./data/species.mjs";
import { computeStats, damage, effectiveSpeed } from "./stats.mjs";

const ACTOR_PLAYER = 1;
const ACTOR_ENEMY = 2;
const KIND_ACCURACY = 1;
const KIND_DAMAGE = 2;
const KIND_CRIT = 3;
const KIND_STATUS = 4;
const KIND_PARA = 5;

// Types that cannot receive a given status condition.
const STATUS_IMMUNE = {
  burn: ["fire"],
  paralysis: ["electric"],
  poison: ["poison", "steel"],
};

export function makeMon(speciesId, level, slot) {
  const entry = speciesData(speciesId);
  const stats = computeStats(entry, level);
  return {
    slot,
    species: speciesId,
    types: [...entry.types],
    level,
    stats,
    max_hp: stats.hp,
    hp: stats.hp,
    status: null,
    moves: entry.moves.map((id) => {
      const m = moveData(id);
      return { id, pp: m.pp, max_pp: m.pp };
    }),
    fainted: false,
  };
}

function canApplyStatus(target, kind) {
  if (target.status) return false;
  const immune = STATUS_IMMUNE[kind] || [];
  return !target.types.some((t) => immune.includes(t));
}

// Deterministic point estimate of a move's damage, used by the enemy AI to pick
// its move and by planners to compare options without consuming RNG.
export function estimateDamage(attacker, defender, moveId) {
  const move = moveData(moveId);
  if (move.category === "status" || move.power <= 0) return 0;
  const result = damage(attacker, defender, move, 0.5, 1);
  return result.amount;
}

// Enemy move choice: the legal move with the highest estimated damage against the
// current player active, breaking ties by move slot order. Fully deterministic.
export function enemyChooseMove(enemy, target) {
  let best = 0;
  let bestDamage = -1;
  enemy.moves.forEach((slot, index) => {
    if (slot.pp <= 0) return;
    const est = estimateDamage(enemy, target, slot.id);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return best;
}

function applyMove(run, attacker, defender, actor, moveIndex, report) {
  const slot = attacker.moves[moveIndex];
  const move = moveData(slot.id);

  if (attacker.status === "paralysis") {
    const para = roll(run.seed, run.wave, run.turn, actor, KIND_PARA);
    if (para < 0.25) {
      report.events.push({ actor, kind: "fully_paralyzed", species: attacker.species });
      return;
    }
  }

  if (slot.pp > 0) slot.pp -= 1;

  const acc = roll(run.seed, run.wave, run.turn, actor, KIND_ACCURACY);
  if (acc >= move.accuracy / 100) {
    report.events.push({ actor, kind: "miss", move: slot.id });
    return;
  }

  const randomRoll = roll(run.seed, run.wave, run.turn, actor, KIND_DAMAGE);
  const critRoll = roll(run.seed, run.wave, run.turn, actor, KIND_CRIT);
  const dmg = damage(attacker, defender, move, randomRoll, critRoll);
  if (dmg.multiplier === 0) {
    report.events.push({ actor, kind: "immune", move: slot.id });
    return;
  }
  defender.hp = Math.max(0, defender.hp - dmg.amount);
  report.events.push({
    actor,
    kind: "hit",
    move: slot.id,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    target_hp: defender.hp,
  });
  if (defender.hp <= 0) {
    defender.fainted = true;
    return;
  }

  if (move.status && defender.hp > 0) {
    const statusRoll = roll(run.seed, run.wave, run.turn, actor, KIND_STATUS);
    if (statusRoll < move.status.chance / 100 && canApplyStatus(defender, move.status.kind)) {
      defender.status = move.status.kind;
      report.events.push({ actor, kind: "status", status: move.status.kind, target: defender.species });
    }
  }
}

function residualDamage(mon, report, actor) {
  if (mon.fainted || mon.hp <= 0) return;
  if (mon.status === "burn") {
    const chip = Math.max(1, Math.floor(mon.max_hp / 16));
    mon.hp = Math.max(0, mon.hp - chip);
    report.events.push({ actor, kind: "burn_chip", damage: chip, target_hp: mon.hp });
  } else if (mon.status === "poison") {
    const chip = Math.max(1, Math.floor(mon.max_hp / 8));
    mon.hp = Math.max(0, mon.hp - chip);
    report.events.push({ actor, kind: "poison_chip", damage: chip, target_hp: mon.hp });
  }
  if (mon.hp <= 0) mon.fainted = true;
}

function firstSurvivor(team) {
  return team.findIndex((mon) => !mon.fainted && mon.hp > 0);
}

// Heal phase between waves: surviving party members recover a fraction of their maximum
// hit points and shed status conditions. Fainted party members are not revived.
function healTeam(run, cfg) {
  const fraction = cfg.heal_fraction_between_waves || 0;
  if (fraction <= 0) return;
  for (const mon of run.team) {
    if (mon.fainted || mon.hp <= 0) continue;
    mon.hp = Math.min(mon.max_hp, mon.hp + Math.floor(mon.max_hp * fraction));
    mon.status = null;
  }
}

// Advance to the next enemy after a knockout, or finish the run when the gauntlet
// is cleared. Returns the score earned from the knockout and clear bonus.
function advanceEnemy(run, cfg, report) {
  const defeated = run.enemy;
  run.defeated_count += 1;
  let earned = cfg.scoring.faint_points + defeated.level * cfg.scoring.level_points;
  earned += cfg.scoring.wave_clear_bonus * (run.wave + 1);
  report.events.push({ kind: "enemy_defeated", species: defeated.species, wave: run.wave + 1 });

  run.wave += 1;
  if (run.wave >= run.enemies.length) {
    run.enemy = null;
    run.status = "complete";
    run.end_reason = "cleared_all_waves";
  } else {
    run.enemy = run.enemies[run.wave];
    healTeam(run, cfg);
  }
  return earned;
}

// Resolve one decision. action is { type: "move", index } or
// { type: "switch", index }. Mutates run, updates run.score, and returns a turn
// report. Forced switches (after a faint) do not trigger an enemy attack.
export function resolveTurn(run, cfg, action) {
  const report = { wave: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;
  const player = run.team[run.active];

  if (run.pending === "switch") {
    if (action.type !== "switch") {
      throw new Error("a fainted party member must be replaced with a switch action");
    }
    run.active = action.index;
    run.pending = null;
    report.events.push({ kind: "forced_switch", to: run.team[run.active].species });
    report.score_delta = run.score - startScore;
    return report;
  }

  const enemy = run.enemy;

  if (action.type === "switch") {
    run.active = action.index;
    report.events.push({ kind: "switch", to: run.team[run.active].species });
    const enemyMove = enemyChooseMove(enemy, run.team[run.active]);
    applyMove(run, enemy, run.team[run.active], ACTOR_ENEMY, enemyMove, report);
  } else {
    const current = run.team[run.active];
    const enemyMove = enemyChooseMove(enemy, current);
    const playerFaster = effectiveSpeed(current) >= effectiveSpeed(enemy);
    const order = playerFaster
      ? [[current, enemy, ACTOR_PLAYER, action.index], [enemy, current, ACTOR_ENEMY, enemyMove]]
      : [[enemy, current, ACTOR_ENEMY, enemyMove], [current, enemy, ACTOR_PLAYER, action.index]];
    for (const [attacker, defender, actor, moveIndex] of order) {
      if (attacker.fainted || attacker.hp <= 0) continue;
      if (defender.fainted || defender.hp <= 0) continue;
      applyMove(run, attacker, defender, actor, moveIndex, report);
    }
  }

  residualDamage(run.team[run.active], report, ACTOR_PLAYER);
  if (run.enemy && !run.enemy.fainted) residualDamage(run.enemy, report, ACTOR_ENEMY);

  if (run.enemy && (run.enemy.fainted || run.enemy.hp <= 0)) {
    run.score += advanceEnemy(run, cfg, report);
  }

  if (run.status !== "complete") {
    const active = run.team[run.active];
    if (active.fainted || active.hp <= 0) {
      const next = firstSurvivor(run.team);
      if (next < 0) {
        run.status = "complete";
        run.end_reason = "team_defeated";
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

// End-of-run bonus for surviving party members and leftover hit points.
export function finalBonus(run, cfg) {
  let hpSum = 0;
  let survivors = 0;
  for (const mon of run.team) {
    if (!mon.fainted && mon.hp > 0) {
      survivors += 1;
      hpSum += mon.hp / mon.max_hp;
    }
  }
  return Math.round(survivors * cfg.scoring.survivor_bonus + hpSum * cfg.scoring.hp_bonus);
}
