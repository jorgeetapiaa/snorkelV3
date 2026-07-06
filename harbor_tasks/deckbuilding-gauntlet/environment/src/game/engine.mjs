import { conflict } from "../http/errors.mjs";
import { shuffle, shuffleSeed } from "../util/rng.mjs";
import { cardData } from "./data/cards.mjs";
import { buildEnemy, buildOffers, enemyIntent } from "./data/enemies.mjs";

const KIND_SHUFFLE = 7;

// ---------------------------------------------------------------------------
// Damage helpers. Attack damage is (base + strength), reduced a quarter when the
// attacker is weak, then raised half again when the defender is vulnerable, each
// step floored. Block absorbs damage before life.
// ---------------------------------------------------------------------------

export function hitDamage(base, strength, attackerWeak, defenderVulnerable) {
  let dmg = base + strength;
  if (dmg < 0) dmg = 0;
  if (attackerWeak > 0) dmg = Math.floor(dmg * 0.75);
  if (defenderVulnerable > 0) dmg = Math.floor(dmg * 1.5);
  return dmg;
}

function applyToEnemy(run, dmg) {
  const enemy = run.enemy;
  const absorbed = Math.min(enemy.block, dmg);
  enemy.block -= absorbed;
  enemy.hp -= dmg - absorbed;
}

function applyToPlayer(run, dmg) {
  const absorbed = Math.min(run.block, dmg);
  run.block -= absorbed;
  run.hp -= dmg - absorbed;
}

// ---------------------------------------------------------------------------
// Draw pile management.
// ---------------------------------------------------------------------------

function reshuffleIfNeeded(run) {
  if (run.drawPile.length > 0 || run.discardPile.length === 0) return;
  const seed = shuffleSeed(run.seed, run.fight, run.reshuffleCount + 1, KIND_SHUFFLE);
  run.drawPile = shuffle(run.discardPile, seed);
  run.discardPile = [];
  run.reshuffleCount += 1;
}

function drawCards(run, count) {
  for (let i = 0; i < count; i += 1) {
    reshuffleIfNeeded(run);
    if (run.drawPile.length === 0) break;
    run.hand.push(run.drawPile.pop());
  }
}

// ---------------------------------------------------------------------------
// Fight and turn lifecycle.
// ---------------------------------------------------------------------------

export function startFight(run, cfg) {
  run.phase = "combat";
  run.energy = 0;
  run.block = 0;
  run.strength = 0;
  run.dexterity = 0;
  run.weak = 0;
  run.vulnerable = 0;
  run.poison = 0;
  run.powers = { strength_per_turn: 0, poison_per_turn: 0 };
  run.enemy = buildEnemy(cfg, run.fight);
  run.reshuffleCount = 0;
  run.turn = 0;
  run.discardPile = [];
  run.hand = [];
  const seed = shuffleSeed(run.seed, run.fight, 0, KIND_SHUFFLE);
  run.drawPile = shuffle(run.deck, seed);
  startPlayerTurn(run, cfg);
}

function startPlayerTurn(run, cfg) {
  run.turn += 1;
  run.block = 0;
  run.strength += run.powers.strength_per_turn;
  if (run.powers.poison_per_turn > 0) run.enemy.poison += run.powers.poison_per_turn;
  if (run.poison > 0) {
    applyPlayerPoison(run);
    if (run.hp <= 0) {
      finishRun(run, cfg, "defeated");
      return;
    }
  }
  run.energy = cfg.base_energy;
  drawCards(run, cfg.hand_size);
  run.enemy.intent = enemyIntent(cfg, run.seed, run.fight, run.turn);
  if (run.turn > cfg.turn_cap) {
    finishRun(run, cfg, "stalled");
  }
}

function applyPlayerPoison(run) {
  run.hp -= run.poison;
  run.poison = Math.max(0, run.poison - 1);
}

function playCard(run, cfg, index, report) {
  if (run.phase !== "combat") throw conflict("no combat is in progress");
  if (index < 0 || index >= run.hand.length) throw conflict("hand index out of range");
  const id = run.hand[index];
  const card = cardData(id);
  if (run.energy < card.cost) throw conflict("not enough energy to play that card");
  run.energy -= card.cost;
  run.hand.splice(index, 1);
  const fx = card.effects;

  if (fx.strength) run.strength += fx.strength;
  if (fx.dexterity) run.dexterity += fx.dexterity;
  if (fx.strength_per_turn) run.powers.strength_per_turn += fx.strength_per_turn;
  if (fx.poison_per_turn) run.powers.poison_per_turn += fx.poison_per_turn;
  if (fx.block) run.block += fx.block + run.dexterity;
  if (fx.damage) {
    const hits = fx.hits || 1;
    for (let h = 0; h < hits; h += 1) {
      applyToEnemy(run, hitDamage(fx.damage, run.strength, run.weak, run.enemy.vulnerable));
      if (run.enemy.hp <= 0) break;
    }
  }
  if (fx.poison) run.enemy.poison += fx.poison;
  if (fx.poison_multiply) run.enemy.poison = Math.floor(run.enemy.poison * fx.poison_multiply);
  if (fx.vulnerable) run.enemy.vulnerable += fx.vulnerable;
  if (fx.weak) run.enemy.weak += fx.weak;
  if (fx.energy) run.energy += fx.energy;
  if (fx.draw) drawCards(run, fx.draw);

  if (card.type !== "power") run.discardPile.push(id);
  report.events.push({ kind: "play", card: id, cost: card.cost });

  if (run.enemy.hp <= 0) winFight(run, cfg, report);
}

function endTurn(run, cfg, report) {
  if (run.phase !== "combat") throw conflict("no combat is in progress");
  while (run.hand.length > 0) run.discardPile.push(run.hand.pop());
  run.weak = Math.max(0, run.weak - 1);
  run.vulnerable = Math.max(0, run.vulnerable - 1);
  enemyTurn(run, cfg, report);
  if (run.status === "complete" || run.phase !== "combat") return;
  startPlayerTurn(run, cfg);
}

function enemyTurn(run, cfg, report) {
  const enemy = run.enemy;
  enemy.block = 0;
  if (enemy.poison > 0) {
    enemy.hp -= enemy.poison;
    enemy.poison = Math.max(0, enemy.poison - 1);
    if (enemy.hp <= 0) {
      winFight(run, cfg, report);
      return;
    }
  }
  const intent = enemy.intent;
  if (intent.kind === "attack" || intent.kind === "attack_weak" || intent.kind === "attack_vulnerable") {
    const dmg = hitDamage(intent.value, enemy.strength, enemy.weak, run.vulnerable);
    applyToPlayer(run, dmg);
    if (intent.weak) run.weak += intent.weak;
    if (intent.vulnerable) run.vulnerable += intent.vulnerable;
    report.events.push({ kind: "enemy_attack", damage: dmg, health: run.hp });
  } else if (intent.kind === "defend") {
    enemy.block += intent.value;
    report.events.push({ kind: "enemy_defend", block: intent.value });
  } else if (intent.kind === "buff") {
    enemy.strength += intent.value;
    report.events.push({ kind: "enemy_buff", strength: intent.value });
  }
  enemy.weak = Math.max(0, enemy.weak - 1);
  enemy.vulnerable = Math.max(0, enemy.vulnerable - 1);
  if (run.hp <= 0) finishRun(run, cfg, "defeated");
}

function winFight(run, cfg, report) {
  run.wins += 1;
  run.score += cfg.scoring.win_points + (run.fight + 1) * cfg.scoring.fight_points;
  report.events.push({ kind: "fight_win", fight: run.fight + 1 });
  run.fight += 1;
  run.enemy = null;
  if (run.fight >= run.fightsTotal) {
    finishRun(run, cfg, "cleared_gauntlet");
    return;
  }
  run.hp = Math.min(run.maxHp, run.hp + cfg.heal_between);
  run.phase = "reward";
  run.offers = buildOffers(cfg, run.seed, run.fight);
  run.hand = [];
  run.drawPile = [];
  run.discardPile = [];
}

function pickReward(run, cfg, index, report) {
  if (run.phase !== "reward") throw conflict("there is no reward to pick right now");
  if (!Array.isArray(run.offers) || index < 0 || index >= run.offers.length) {
    throw conflict("reward index out of range");
  }
  const chosen = run.offers[index];
  run.deck.push(chosen);
  run.offers = null;
  report.events.push({ kind: "pick", card: chosen });
  startFight(run, cfg);
}

function skipReward(run, cfg, report) {
  if (run.phase !== "reward") throw conflict("there is no reward to skip right now");
  run.offers = null;
  report.events.push({ kind: "skip" });
  startFight(run, cfg);
}

function finishRun(run, cfg, reason) {
  run.status = "complete";
  run.end_reason = reason;
  run.phase = null;
  run.score += finalBonus(run, cfg);
}

export function finalBonus(run, cfg) {
  return Math.round(Math.max(0, run.hp) * cfg.scoring.hp_bonus + run.wins * cfg.scoring.win_bonus);
}

// Resolve one decision. action is one of:
//   { type: "play", index }   play the hand card at index (combat phase)
//   { type: "end" }           end the player turn and let the enemy act
//   { type: "pick", index }   add reward offer index to the deck (reward phase)
//   { type: "skip" }          decline the reward to keep the deck lean (reward)
// Mutates run, updates run.score, and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the run is already complete");
  const report = { fight: run.fight + 1, phase: run.phase, events: [], score_delta: 0 };
  const startScore = run.score;
  switch (action.type) {
    case "play":
      playCard(run, cfg, action.index, report);
      break;
    case "end":
      endTurn(run, cfg, report);
      break;
    case "pick":
      pickReward(run, cfg, action.index, report);
      break;
    case "skip":
      skipReward(run, cfg, report);
      break;
    default:
      throw conflict("unknown action type");
  }
  report.score_delta = run.score - startScore;
  return report;
}
