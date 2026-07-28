import { badRequest, conflict } from "../http/errors.mjs";
import {
  boardHasTaunt,
  cleanupBoard,
  damageCreature,
  drawCards,
  makeInstance,
  performAttack,
} from "./combat.mjs";
import { CARDS } from "./data/cards.mjs";
import { buildPool, deckIssues, shuffleDeck } from "./deck.mjs";
import { levelConfig } from "./levels.mjs";
import { buildOpponentDeck, opponentTurn } from "./opponent.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic run scaffolding for a level and seed: the seeded card
// pool the player drafts from during the construct phase. Duels are created lazily
// once the deck is locked (see startDuel).
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const pool = buildPool(Number(seed), cfg);
  return { cfg, pool };
}

function freshSide(life, deck, startMaxMana) {
  return {
    life,
    max_life: life,
    mana: 0,
    max_mana: startMaxMana,
    board: [],
    hand: [],
    deck: deck.slice(),
    fatigue: 0,
  };
}

export class TradingCardGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, pool } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      level: this.level,
      phase: "construct",
      pool,
      deck: [],
      duelIndex: 0,
      duel: null,
      nextUid: 0,
      score: 0,
      duels_won: 0,
      status: "active",
      end_reason: null,
      last_events: [],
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
    if (this.run.status === "complete") throw conflict("the run is already complete");
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}

// Create the duel at the given index using the locked deck and the seeded
// opponent deck, deal opening hands, and begin the player's first turn.
function startDuel(run, cfg, index) {
  const heroDeck = shuffleDeck(run.deck, run.seed, index);
  const foeDeck = buildOpponentDeck(run.seed, index, cfg);
  const foeLife = cfg.opponent.life_base + index * cfg.opponent.life_grow;
  const foeStartMana = Math.floor(index / cfg.opponent.mana_bonus_every);
  run.duel = {
    index,
    turn: 1,
    whose: "you",
    hero: freshSide(cfg.hero_life, heroDeck, 0),
    foe: freshSide(foeLife, foeDeck, foeStartMana),
  };
  drawCards(run.duel.hero, cfg.opening_hand);
  drawCards(run.duel.foe, cfg.opponent.opening_hand);
  smoothOpening(run.duel.hero, cfg);
  smoothOpening(run.duel.foe, cfg);
  startPlayerTurn(run, cfg);
}

// Deterministic opening-hand smoothing (a mulligan): guarantee the opening hand
// holds at least mulligan_min cheap cards (cost <= mulligan_cost) when the deck can
// supply them, by swapping the most expensive cards in hand for the first cheap
// cards in the deck and bottoming the dumped cards. Applied symmetrically to both
// sides so it never favours either player, only cutting draw-screw variance.
function smoothOpening(side, cfg) {
  const need = cfg.mulligan_min ?? 1;
  const maxCost = cfg.mulligan_cost ?? 2;
  const isCheap = (id) => CARDS[id].cost <= maxCost;
  let deficit = need - side.hand.filter(isCheap).length;
  let guard = 0;
  while (deficit > 0 && guard < 20) {
    guard += 1;
    const deckIndex = side.deck.findIndex(isCheap);
    if (deckIndex < 0) break;
    let hi = -1;
    let hc = -1;
    side.hand.forEach((id, i) => {
      if (CARDS[id].cost > hc) {
        hc = CARDS[id].cost;
        hi = i;
      }
    });
    if (hi < 0) break;
    const cheap = side.deck.splice(deckIndex, 1)[0];
    const dumped = side.hand[hi];
    side.hand[hi] = cheap;
    side.deck.push(dumped);
    deficit -= 1;
  }
}

// Begin the player's turn: ramp maximum mana by one up to the cap and refill,
// wake the player's creatures, and draw for the turn. Fatigue on an empty deck can
// end the duel here.
function startPlayerTurn(run, cfg) {
  const hero = run.duel.hero;
  hero.max_mana = Math.min(cfg.mana_cap, hero.max_mana + 1);
  hero.mana = hero.max_mana;
  for (const c of hero.board) {
    c.sick = false;
    c.has_attacked = false;
  }
  drawCards(hero, 1);
  run.duel.whose = "you";
  if (hero.life <= 0) loseDuel(run, "defeated");
}

function winDuel(run, cfg) {
  const index = run.duel.index;
  const bounty = cfg.bounty.base + index * cfg.bounty.grow;
  const lifeBonus = Math.max(0, run.duel.hero.life) * cfg.score.life_bonus_weight;
  run.score += bounty + lifeBonus;
  run.duels_won += 1;
  if (index + 1 >= cfg.duels) {
    run.status = "complete";
    run.end_reason = "gauntlet_cleared";
    return;
  }
  run.duelIndex = index + 1;
  startDuel(run, cfg, run.duelIndex);
}

function loseDuel(run, reason) {
  run.status = "complete";
  run.end_reason = reason;
}

function normalizeTarget(target) {
  if (target === "face") return "face";
  if (Number.isInteger(target)) return target;
  return undefined;
}

// Resolve one player action against the run. Construct-phase actions are add,
// remove, and lock; duel-phase actions are play, attack, and end. Mutates run and
// returns a report of the events that occurred.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the run is already complete");
  const events = [];

  if (run.phase === "construct") {
    resolveConstruct(run, cfg, action, events);
  } else {
    resolveDuel(run, cfg, action, events);
  }

  run.last_events = events;
  return { phase: run.phase, events };
}

function resolveConstruct(run, cfg, action, events) {
  const rule = cfg.deck_rule;
  if (action.type === "add") {
    if (action.index < 0 || action.index >= run.pool.length) throw badRequest("pool index out of range");
    if (run.deck.length >= rule.deck_size) throw conflict("the deck is already full");
    const id = run.pool[action.index];
    const copies = run.deck.filter((c) => c === id).length;
    if (copies >= rule.max_copies) throw conflict(`already at ${rule.max_copies} copies of ${id}`);
    run.deck.push(id);
    events.push({ kind: "add", card: id, deck_size: run.deck.length });
    return;
  }
  if (action.type === "remove") {
    if (action.index < 0 || action.index >= run.deck.length) throw badRequest("deck index out of range");
    const [id] = run.deck.splice(action.index, 1);
    events.push({ kind: "remove", card: id, deck_size: run.deck.length });
    return;
  }
  if (action.type === "lock") {
    const issues = deckIssues(run.deck, run.pool, rule);
    if (issues.length) throw conflict(`deck is not legal: ${issues.join("; ")}`);
    run.phase = "duel";
    run.duelIndex = 0;
    startDuel(run, cfg, 0);
    events.push({ kind: "lock", duel: 0 });
    return;
  }
  throw conflict("that action is not available during the construct phase");
}

function resolveDuel(run, cfg, action, events) {
  const duel = run.duel;
  const hero = duel.hero;
  const foe = duel.foe;

  if (action.type === "play") {
    if (action.index < 0 || action.index >= hero.hand.length) throw badRequest("hand index out of range");
    const cardId = hero.hand[action.index];
    const card = CARDS[cardId];
    if (card.cost > hero.mana) throw conflict("not enough mana to play that card");
    if (card.type === "creature") {
      if (hero.board.length >= cfg.board_cap) throw conflict("your board is full");
      hero.mana -= card.cost;
      hero.hand.splice(action.index, 1);
      run.nextUid += 1;
      hero.board.push(makeInstance(cardId, run.nextUid));
      events.push({ kind: "play_creature", card: cardId });
    } else {
      playSpell(run, cfg, hero, foe, action, card, events);
      hero.mana -= card.cost;
      hero.hand.splice(action.index, 1);
      cleanupBoard(foe);
      cleanupBoard(hero);
    }
    if (foe.life <= 0) {
      winDuel(run, cfg);
    }
    return;
  }

  if (action.type === "attack") {
    if (action.index < 0 || action.index >= hero.board.length) throw badRequest("attacker index out of range");
    const attacker = hero.board[action.index];
    if (attacker.sick) throw conflict("that creature is summoning sick and cannot attack yet");
    if (attacker.has_attacked) throw conflict("that creature has already attacked this turn");
    if (attacker.attack <= 0) throw conflict("that creature has no attack");
    const target = action.target;
    if (boardHasTaunt(foe)) {
      if (target === "face") throw conflict("you must attack a taunt creature first");
      if (!foe.board[target] || foe.board[target].keyword !== "taunt") {
        throw conflict("you must attack a taunt creature first");
      }
    }
    if (target !== "face") {
      if (!Number.isInteger(target) || target < 0 || target >= foe.board.length) {
        throw badRequest("attack target out of range");
      }
    }
    performAttack(hero, action.index, foe, target, events);
    cleanupBoard(foe);
    cleanupBoard(hero);
    if (foe.life <= 0) {
      winDuel(run, cfg);
    }
    return;
  }

  if (action.type === "end") {
    const foeEvents = opponentTurn(run, cfg);
    for (const e of foeEvents) events.push(e);
    if (foe.life <= 0) {
      winDuel(run, cfg);
      return;
    }
    if (hero.life <= 0) {
      loseDuel(run, "defeated");
      return;
    }
    duel.turn += 1;
    if (duel.turn > cfg.turn_cap) {
      loseDuel(run, "stalemate");
      return;
    }
    startPlayerTurn(run, cfg);
    return;
  }

  throw conflict("that action is not available during the duel phase");
}

function playSpell(run, cfg, hero, foe, action, card, events) {
  const effect = card.effect;
  if (effect.kind === "bolt") {
    const target = normalizeTarget(action.target);
    if (target === undefined) throw badRequest("bolt requires a target: \"face\" or an enemy board index");
    if (target === "face") {
      foe.life -= effect.amount;
      events.push({ kind: "bolt_face", card: card.id, amount: effect.amount });
    } else {
      if (target < 0 || target >= foe.board.length) throw badRequest("bolt target out of range");
      damageCreature(foe.board[target], effect.amount);
      events.push({ kind: "bolt_creature", card: card.id, amount: effect.amount });
    }
    return;
  }
  if (effect.kind === "buff") {
    const target = normalizeTarget(action.target);
    if (target === "face" || target === undefined) throw badRequest("buff requires a friendly board index target");
    if (target < 0 || target >= hero.board.length) throw badRequest("buff target out of range");
    hero.board[target].attack += effect.attack;
    hero.board[target].health += effect.health;
    hero.board[target].max_health += effect.health;
    events.push({ kind: "buff", card: card.id });
    return;
  }
  if (effect.kind === "draw") {
    drawCards(hero, effect.count);
    events.push({ kind: "draw", card: card.id, count: effect.count });
    return;
  }
  throw conflict("unknown spell effect");
}
