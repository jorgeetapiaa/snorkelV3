import { conflict } from "../http/errors.mjs";
import { rollInt } from "../util/rng.mjs";
import { playerData, PLAYER_IDS } from "./data/players.mjs";
import { levelConfig } from "./levels.mjs";
import {
  computeChemistry,
  effectiveStats,
  MAX_RANK,
  moraleFactor,
  possessionDamage,
  rankedStats,
  releaseValue,
  rosterSalary,
} from "./stats.mjs";
import { waiverOffers } from "./waivers.mjs";

const KIND_OPPONENT_PLAYER = 4;
const KIND_INJURY = 5;

function buildOpponentRoster(seed, weekIndex, schedule) {
  const pool = PLAYER_IDS.filter((id) => {
    const salary = playerData(id).salary;
    return salary <= schedule.tier_ceil && salary >= schedule.tier_floor;
  });
  const units = [];
  for (let slot = 0; slot < schedule.size; slot += 1) {
    const id = pool[rollInt(pool.length, seed, weekIndex, slot, KIND_OPPONENT_PLAYER)];
    let rank = schedule.rank;
    const salary = playerData(id).salary;
    if (salary >= 4) rank = Math.min(rank, 2);
    if (salary >= 5) rank = 1;
    units.push({ id, rank, fatigue: 0, injured_weeks: 0, started: true });
  }
  return { units, dominant_style: schedule.dominant_style };
}

export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const opponents = cfg.opponent_schedule.map((schedule, index) =>
    buildOpponentRoster(numericSeed, index, schedule),
  );
  const waivers = waiverOffers(numericSeed, 0, 0, cfg.start_lineup_cap, cfg.waiver_size);
  return { cfg, opponents, waivers };
}

function makeCombatant(player, side, slot, chemistry, opponentDominantStyle, morale) {
  const entry = playerData(player.id);
  const stats = effectiveStats(player, chemistry, opponentDominantStyle, morale);
  return {
    id: player.id,
    side,
    slot,
    role: entry.role,
    style: entry.style,
    hp: stats.hp,
    max_hp: stats.hp,
    attack: stats.attack,
    armor: stats.armor,
    speed: stats.speed,
    alive: true,
  };
}

function aliveOn(units, side) {
  return units.filter((u) => u.alive && u.side === side);
}

function chooseTarget(units, attacker) {
  const foes = units.filter((u) => u.alive && u.side !== attacker.side);
  if (foes.length === 0) return null;
  foes.sort((a, b) => {
    const ra = a.role === "front" ? 0 : 1;
    const rb = b.role === "front" ? 0 : 1;
    if (ra !== rb) return ra - rb;
    return a.slot - b.slot;
  });
  return foes[0];
}

export function resolveMatch(playerStarters, opponent, cfg, morale) {
  const playerChem = computeChemistry(playerStarters);
  const enemyChem = computeChemistry(opponent.units);
  const dominantStyle = opponent.dominant_style;
  const units = [];
  playerStarters.forEach((u, i) => units.push(makeCombatant(u, "player", i, playerChem, dominantStyle, morale)));
  opponent.units.forEach((u, i) => units.push(makeCombatant(u, "enemy", i, enemyChem, "offense", 1.0)));

  let tick = 0;
  while (tick < cfg.possession_cap && aliveOn(units, "player").length > 0 && aliveOn(units, "enemy").length > 0) {
    tick += 1;
    const actors = units
      .filter((u) => u.alive)
      .slice()
      .sort((a, b) => {
        if (b.speed !== a.speed) return b.speed - a.speed;
        if (a.side !== b.side) return a.side === "player" ? -1 : 1;
        return a.slot - b.slot;
      });
    for (const actor of actors) {
      if (!actor.alive) continue;
      const target = chooseTarget(units, actor);
      if (!target) break;
      const dmg = possessionDamage(actor, target);
      target.hp = Math.max(0, target.hp - dmg);
      if (target.hp <= 0) target.alive = false;
    }
  }

  const playerAlive = aliveOn(units, "player");
  const enemyAlive = aliveOn(units, "enemy");
  const playerHp = playerAlive.reduce((sum, u) => sum + u.hp, 0);
  const enemyHp = enemyAlive.reduce((sum, u) => sum + u.hp, 0);
  let winner;
  if (enemyAlive.length === 0 && playerAlive.length > 0) winner = "player";
  else if (playerAlive.length === 0 && enemyAlive.length > 0) winner = "enemy";
  else if (playerAlive.length === 0 && enemyAlive.length === 0) winner = "enemy";
  else winner = playerHp > enemyHp ? "player" : "enemy";
  return {
    winner,
    player_survivors: playerAlive.length,
    enemy_survivors: enemyAlive.length,
    player_hp_remaining: playerHp,
    enemy_hp_remaining: enemyHp,
    ticks: tick,
  };
}

function streakBonus(streak, cfg) {
  const magnitude = Math.abs(streak);
  let bonus = 0;
  for (const [threshold, value] of cfg.streak_table) {
    if (magnitude >= threshold) bonus = value;
  }
  return bonus;
}

function interestOn(budget, cfg) {
  return Math.min(cfg.interest_cap, Math.floor(budget / 10));
}

function addLineupXp(run, cfg, amount) {
  run.lineup_xp += amount;
  while (run.lineup_cap < cfg.max_lineup_cap) {
    const need = cfg.lineup_xp[run.lineup_cap];
    if (need == null || run.lineup_xp < need) break;
    run.lineup_xp -= need;
    run.lineup_cap += 1;
  }
}

function starterCount(run) {
  return run.roster.filter((p) => p.started).length;
}

function resolveMerges(run, id) {
  for (let rank = 1; rank < MAX_RANK; rank += 1) {
    let matches = run.roster.filter((p) => p.id === id && p.rank === rank);
    while (matches.length >= 3) {
      const fused = matches.slice(0, 3);
      const wasStarted = fused.some((p) => p.started);
      const fatigue = Math.round(fused.reduce((sum, p) => sum + p.fatigue, 0) / 3);
      for (const player of fused) run.roster.splice(run.roster.indexOf(player), 1);
      run.roster.push({
        id,
        rank: rank + 1,
        started: wasStarted,
        fatigue,
        injured_weeks: 0,
      });
      matches = run.roster.filter((p) => p.id === id && p.rank === rank);
    }
  }
}

function canAcceptPlayer(run, cfg, id) {
  if (run.roster.length < cfg.max_roster) return true;
  const oneRankCopies = run.roster.filter((p) => p.id === id && p.rank === 1).length;
  return oneRankCopies >= 2;
}

function salaryRoom(run, cfg) {
  return cfg.salary_cap - rosterSalary(run.roster);
}

function signPlayer(run, cfg, index, report) {
  if (index < 0 || index >= run.waivers.length) throw conflict("waiver index out of range");
  const id = run.waivers[index];
  if (!id) throw conflict("that waiver slot is empty");
  const salary = playerData(id).salary;
  if (salaryRoom(run, cfg) < salary) throw conflict("not enough salary cap to sign that player");
  if (!canAcceptPlayer(run, cfg, id)) throw conflict("roster is full");
  run.waivers[index] = null;
  run.roster.push({ id, rank: 1, started: false, fatigue: 0, injured_weeks: 0 });
  resolveMerges(run, id);
  report.events.push({ kind: "sign", player: id, salary });
}

function releasePlayer(run, cfg, index, report) {
  const player = run.roster[index];
  if (!player) throw conflict("roster index out of range");
  run.budget += releaseValue(playerData(player.id).salary, player.rank);
  run.roster.splice(index, 1);
  report.events.push({ kind: "release", player: player.id, rank: player.rank });
}

function startPlayer(run, cfg, index, report) {
  const player = run.roster[index];
  if (!player) throw conflict("roster index out of range");
  if (player.injured_weeks > 0) throw conflict("injured players cannot start");
  if (player.started) throw conflict("player is already in the starting lineup");
  if (starterCount(run) >= run.lineup_cap) throw conflict("the starting lineup is full at this cap");
  player.started = true;
  report.events.push({ kind: "start", player: player.id });
}

function restPlayer(run, cfg, index, report) {
  const player = run.roster[index];
  if (!player) throw conflict("roster index out of range");
  if (!player.started) throw conflict("player is already resting");
  player.started = false;
  player.fatigue = Math.max(0, player.fatigue - cfg.fatigue_recovery);
  report.events.push({ kind: "rest", player: player.id, fatigue: player.fatigue });
}

function scoutWaivers(run, cfg, report) {
  if (run.budget < cfg.scout_cost) throw conflict("not enough budget to scout");
  run.budget -= cfg.scout_cost;
  run.scoutCount += 1;
  run.waivers = waiverOffers(run.seed, run.week, run.scoutCount, run.lineup_cap, cfg.waiver_size);
  report.events.push({ kind: "scout", budget: run.budget });
}

function developLineup(run, cfg, report) {
  if (run.lineup_cap >= cfg.max_lineup_cap) throw conflict("already at the maximum lineup cap");
  if (run.budget < cfg.develop_cost) throw conflict("not enough budget to develop");
  run.budget -= cfg.develop_cost;
  addLineupXp(run, cfg, cfg.develop_xp);
  report.events.push({ kind: "develop", lineup_cap: run.lineup_cap, lineup_xp: run.lineup_xp });
}

function applyInjury(run, cfg, report) {
  const starters = run.roster.filter((p) => p.started);
  if (starters.length === 0) return;
  const idx = rollInt(starters.length, run.seed, run.week, starters.length, KIND_INJURY);
  const player = starters[idx];
  const weeks = cfg.injury_weeks_min + rollInt(
    cfg.injury_weeks_max - cfg.injury_weeks_min + 1,
    run.seed,
    run.week,
    idx,
    KIND_INJURY + 1,
  );
  player.injured_weeks = weeks;
  player.started = false;
  report.events.push({ kind: "injury", player: player.id, weeks });
}

function tickInjuries(run) {
  for (const player of run.roster) {
    if (player.injured_weeks > 0) player.injured_weeks -= 1;
  }
}

export function finalBonus(run, cfg) {
  return Math.round(run.fan_support * cfg.scoring.fan_bonus + run.wins * cfg.scoring.win_bonus);
}

function playWeek(run, cfg, report) {
  const opponent = run.opponents[run.week];
  const starters = run.roster.filter((p) => p.started);
  const morale = moraleFactor(run.streak);
  const result = resolveMatch(starters, opponent, cfg, morale);
  report.events.push({
    kind: "match",
    week: run.week + 1,
    winner: result.winner,
    opponent_style: opponent.dominant_style,
    player_survivors: result.player_survivors,
    enemy_survivors: result.enemy_survivors,
    ticks: result.ticks,
  });

  for (const player of starters) {
    player.fatigue = Math.min(100, player.fatigue + cfg.fatigue_per_game);
  }

  if (result.winner === "player") {
    run.wins += 1;
    run.streak = run.streak >= 0 ? run.streak + 1 : 1;
    const earned = cfg.scoring.win_points + (run.week + 1) * cfg.scoring.week_points;
    run.score += earned;
    report.events.push({ kind: "week_win", earned });
  } else {
    run.streak = run.streak <= 0 ? run.streak - 1 : -1;
    const dmg = cfg.loss_base_damage + result.enemy_survivors * cfg.loss_per_survivor;
    run.fan_support = Math.max(0, run.fan_support - dmg);
    applyInjury(run, cfg, report);
    report.events.push({ kind: "week_loss", damage: dmg, fan_support: run.fan_support });
  }

  run.week += 1;
  tickInjuries(run);

  if (run.fan_support <= 0) {
    run.status = "complete";
    run.end_reason = "fan_support_depleted";
  } else if (run.week >= run.opponents.length) {
    run.status = "complete";
    run.end_reason = "season_complete";
  } else {
    const income = cfg.base_income + interestOn(run.budget, cfg) + streakBonus(run.streak, cfg);
    run.budget += income;
    addLineupXp(run, cfg, cfg.passive_xp);
    run.scoutCount = 0;
    run.waivers = waiverOffers(run.seed, run.week, 0, run.lineup_cap, cfg.waiver_size);
    report.events.push({
      kind: "week_start",
      week: run.week + 1,
      budget: run.budget,
      income,
      lineup_cap: run.lineup_cap,
    });
  }

  if (run.status === "complete") {
    run.score += finalBonus(run, cfg);
  }
}

export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the season is already complete");
  const report = { week: run.week + 1, events: [], score_delta: 0 };
  const startScore = run.score;
  switch (action.type) {
    case "sign":
      signPlayer(run, cfg, action.index, report);
      break;
    case "release":
      releasePlayer(run, cfg, action.index, report);
      break;
    case "start":
      startPlayer(run, cfg, action.index, report);
      break;
    case "rest":
      restPlayer(run, cfg, action.index, report);
      break;
    case "scout":
      scoutWaivers(run, cfg, report);
      break;
    case "develop":
      developLineup(run, cfg, report);
      break;
    case "play":
      playWeek(run, cfg, report);
      break;
    default:
      throw conflict("unknown action type");
  }
  report.score_delta = run.score - startScore;
  return report;
}
