import { conflict } from "../http/errors.mjs";
import { unitData } from "./data/units.mjs";
import { shopOffers } from "./shop.mjs";
import {
  attackDamage,
  computeSynergies,
  effectiveStats,
  MAX_STAR,
  sellValue,
} from "./stats.mjs";

// ---------------------------------------------------------------------------
// Combat: a deterministic auto-battle between two fielded squads.
// ---------------------------------------------------------------------------

function makeCombatant(unit, side, slot, synergies) {
  const entry = unitData(unit.id);
  const stats = effectiveStats(unit, synergies);
  return {
    id: unit.id,
    side,
    slot,
    role: entry.role,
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

// Pick a target for an attacker: front-role enemies are struck before back-role
// enemies, and ties break by board slot. Carries are protected behind a front
// line for exactly this reason.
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

// Resolve a battle between two arrays of fielded units, each entry { id, star }.
// Combat runs in ticks; within a tick every living unit acts once in order of
// speed (descending), the player side acting first on a tie, then board slot.
// An attack deals attack minus armor (floored at 1) and is applied immediately,
// so a unit slain earlier in the tick does not get to act. The battle ends when
// one side is empty or the tick cap is reached, after which the side with more
// total remaining life wins; an exact tie or a mutual wipe is a defending-side
// (enemy) win. Fully deterministic: no random rolls are consumed.
export function resolveBattle(playerFielded, enemyFielded, cfg) {
  const playerSyn = computeSynergies(playerFielded);
  const enemySyn = computeSynergies(enemyFielded);
  const units = [];
  playerFielded.forEach((u, i) => units.push(makeCombatant(u, "player", i, playerSyn)));
  enemyFielded.forEach((u, i) => units.push(makeCombatant(u, "enemy", i, enemySyn)));

  let tick = 0;
  while (tick < cfg.combat_tick_cap && aliveOn(units, "player").length > 0 && aliveOn(units, "enemy").length > 0) {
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
      const dmg = attackDamage(actor, target);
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

// ---------------------------------------------------------------------------
// Economy and shop helpers.
// ---------------------------------------------------------------------------

function streakBonus(streak, cfg) {
  const magnitude = Math.abs(streak);
  let bonus = 0;
  for (const [threshold, value] of cfg.streak_table) {
    if (magnitude >= threshold) bonus = value;
  }
  return bonus;
}

function interestOn(gold, cfg) {
  return Math.min(cfg.interest_cap, Math.floor(gold / 10));
}

function addXp(run, cfg, amount) {
  run.xp += amount;
  while (run.level < cfg.max_level) {
    const need = cfg.level_xp[run.level];
    if (need == null || run.xp < need) break;
    run.xp -= need;
    run.level += 1;
  }
}

function fieldedCount(run) {
  return run.roster.filter((u) => u.fielded).length;
}

// Resolve merges for a unit id: three copies at the same star fuse into one copy
// at the next star, inheriting fielded status if any merged copy was fielded.
function resolveMerges(run, id) {
  for (let star = 1; star < MAX_STAR; star += 1) {
    let matches = run.roster.filter((u) => u.id === id && u.star === star);
    while (matches.length >= 3) {
      const fused = matches.slice(0, 3);
      const wasFielded = fused.some((u) => u.fielded);
      for (const unit of fused) run.roster.splice(run.roster.indexOf(unit), 1);
      run.roster.push({ id, star: star + 1, fielded: wasFielded });
      matches = run.roster.filter((u) => u.id === id && u.star === star);
    }
  }
}

function canAcceptUnit(run, cfg, id) {
  if (run.roster.length < cfg.max_roster) return true;
  const oneStarCopies = run.roster.filter((u) => u.id === id && u.star === 1).length;
  return oneStarCopies >= 2;
}

function buyUnit(run, cfg, index, report) {
  if (index < 0 || index >= run.shop.length) throw conflict("shop index out of range");
  const id = run.shop[index];
  if (!id) throw conflict("that shop slot is empty");
  const cost = unitData(id).cost;
  if (run.gold < cost) throw conflict("not enough gold to buy that unit");
  if (!canAcceptUnit(run, cfg, id)) throw conflict("roster is full");
  run.gold -= cost;
  run.shop[index] = null;
  run.roster.push({ id, star: 1, fielded: false });
  resolveMerges(run, id);
  report.events.push({ kind: "buy", unit: id, cost });
}

function sellUnit(run, cfg, index, report) {
  const unit = run.roster[index];
  if (!unit) throw conflict("roster index out of range");
  run.gold += sellValue(unitData(unit.id).cost, unit.star);
  run.roster.splice(index, 1);
  report.events.push({ kind: "sell", unit: unit.id, star: unit.star });
}

function fieldUnit(run, cfg, index, report) {
  const unit = run.roster[index];
  if (!unit) throw conflict("roster index out of range");
  if (unit.fielded) throw conflict("unit is already fielded");
  if (fieldedCount(run) >= run.level) throw conflict("the board is full at this level");
  unit.fielded = true;
  report.events.push({ kind: "field", unit: unit.id });
}

function benchUnit(run, cfg, index, report) {
  const unit = run.roster[index];
  if (!unit) throw conflict("roster index out of range");
  if (!unit.fielded) throw conflict("unit is already benched");
  unit.fielded = false;
  report.events.push({ kind: "bench", unit: unit.id });
}

function rollShop(run, cfg, report) {
  if (run.gold < cfg.roll_cost) throw conflict("not enough gold to reroll");
  run.gold -= cfg.roll_cost;
  run.rollCount += 1;
  run.shop = shopOffers(run.seed, run.round, run.rollCount, run.level, cfg.shop_size);
  report.events.push({ kind: "roll", gold: run.gold });
}

function buyXp(run, cfg, report) {
  if (run.level >= cfg.max_level) throw conflict("already at the maximum level");
  if (run.gold < cfg.xp_cost) throw conflict("not enough gold to buy experience");
  run.gold -= cfg.xp_cost;
  addXp(run, cfg, cfg.xp_per_buy);
  report.events.push({ kind: "xp", level: run.level, xp: run.xp });
}

// End-of-run bonus for surviving life and rounds won.
export function finalBonus(run, cfg) {
  return Math.round(run.health * cfg.scoring.health_bonus + run.wins * cfg.scoring.win_bonus);
}

function endRound(run, cfg, report) {
  const enemy = run.enemies[run.round];
  const fielded = run.roster.filter((u) => u.fielded);
  const result = resolveBattle(fielded, enemy.units, cfg);
  report.events.push({
    kind: "combat",
    round: run.round + 1,
    winner: result.winner,
    player_survivors: result.player_survivors,
    enemy_survivors: result.enemy_survivors,
    ticks: result.ticks,
  });

  if (result.winner === "player") {
    run.wins += 1;
    run.streak = run.streak >= 0 ? run.streak + 1 : 1;
    const earned = cfg.scoring.win_points + (run.round + 1) * cfg.scoring.round_points;
    run.score += earned;
    report.events.push({ kind: "round_win", earned });
  } else {
    run.streak = run.streak <= 0 ? run.streak - 1 : -1;
    const dmg = cfg.loss_base_damage + result.enemy_survivors * cfg.loss_per_survivor;
    run.health = Math.max(0, run.health - dmg);
    report.events.push({ kind: "round_loss", damage: dmg, health: run.health });
  }

  run.round += 1;
  if (run.health <= 0) {
    run.status = "complete";
    run.end_reason = "eliminated";
  } else if (run.round >= run.enemies.length) {
    run.status = "complete";
    run.end_reason = "survived_all_rounds";
  } else {
    const income = cfg.base_income + interestOn(run.gold, cfg) + streakBonus(run.streak, cfg);
    run.gold += income;
    addXp(run, cfg, cfg.passive_xp);
    run.rollCount = 0;
    run.shop = shopOffers(run.seed, run.round, 0, run.level, cfg.shop_size);
    report.events.push({ kind: "round_start", round: run.round + 1, gold: run.gold, income, level: run.level });
  }

  if (run.status === "complete") {
    run.score += finalBonus(run, cfg);
  }
}

// Resolve one decision. action is one of:
//   { type: "buy", index }     buy shop slot index into the roster (auto-merges)
//   { type: "sell", index }    sell roster unit at index for its refund
//   { type: "field", index }   move a benched roster unit onto the board
//   { type: "bench", index }   move a fielded roster unit back to the bench
//   { type: "roll" }           reroll the shop for roll_cost gold
//   { type: "xp" }             buy experience for xp_cost gold
//   { type: "end" }            lock the board and fight the round's enemy
// Mutates run, updates run.score, and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the run is already complete");
  const report = { round: run.round + 1, events: [], score_delta: 0 };
  const startScore = run.score;
  switch (action.type) {
    case "buy":
      buyUnit(run, cfg, action.index, report);
      break;
    case "sell":
      sellUnit(run, cfg, action.index, report);
      break;
    case "field":
      fieldUnit(run, cfg, action.index, report);
      break;
    case "bench":
      benchUnit(run, cfg, action.index, report);
      break;
    case "roll":
      rollShop(run, cfg, report);
      break;
    case "xp":
      buyXp(run, cfg, report);
      break;
    case "end":
      endRound(run, cfg, report);
      break;
    default:
      throw conflict("unknown action type");
  }
  report.score_delta = run.score - startScore;
  return report;
}
