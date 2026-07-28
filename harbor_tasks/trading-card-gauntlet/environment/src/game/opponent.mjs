import { rollInt, shuffledIndices } from "../util/rng.mjs";
import { CARDS, CREATURE_IDS, SPELL_IDS } from "./data/cards.mjs";
import {
  boardHasTaunt,
  cleanupBoard,
  damageCreature,
  drawCards,
  factionBonus,
  makeInstance,
  performAttack,
} from "./combat.mjs";

function opponentKills(attacker, defender) {
  if (defender.shield) return false;
  return attacker.attack + factionBonus(attacker.faction, defender.faction) >= defender.health;
}
function opponentSurvives(attacker, defender) {
  if (attacker.shield) return true;
  return attacker.health > defender.attack;
}

const KIND_OPP_CARD = 21;
const KIND_OPP_SHUFFLE = 22;

// Build the opponent deck for one duel. As the gauntlet deepens the drawn cost
// band rises, so later opponents field bigger, tougher boards. The deck is a
// deterministic function of the seed and the duel index. Returns an ordered list
// of card ids; the front of the list is drawn first.
export function buildOpponentDeck(seed, duelIndex, cfg) {
  const o = cfg.opponent;
  const numericSeed = Number(seed);
  const floor = Math.max(1, Math.round(o.cost_floor_base + duelIndex * o.cost_floor_grow));
  const ceil = Math.min(7, Math.max(floor + 1, Math.round(o.cost_ceil_base + duelIndex * o.cost_ceil_grow)));
  let creatures = CREATURE_IDS.filter((id) => CARDS[id].cost >= floor && CARDS[id].cost <= ceil);
  let spells = SPELL_IDS.filter((id) => CARDS[id].cost <= ceil);
  if (creatures.length === 0) creatures = CREATURE_IDS.slice();
  if (spells.length === 0) spells = SPELL_IDS.slice();
  const size = o.deck_size;
  const creatureCount = Math.round(size * o.creature_ratio);
  const deck = [];
  for (let slot = 0; slot < size; slot += 1) {
    const pool = slot < creatureCount ? creatures : spells;
    deck.push(pool[rollInt(pool.length, numericSeed, duelIndex, KIND_OPP_CARD, slot)]);
  }
  const order = shuffledIndices(deck.length, numericSeed, KIND_OPP_SHUFFLE, duelIndex);
  return order.map((i) => deck[i]);
}

function opponentPlayable(cardId, foe, cfg) {
  const card = CARDS[cardId];
  if (card.cost > foe.mana) return false;
  if (card.type === "creature") return foe.board.length < cfg.board_cap;
  if (card.effect.kind === "buff") return foe.board.some((c) => c.attack < 6);
  return true;
}

// Choose the next card the opponent should play, preferring the most expensive
// affordable card, creatures before spells, and earlier hand slots to break ties.
// Returns the hand index or -1 when nothing should be played.
function chooseOpponentPlay(foe, cfg) {
  let best = -1;
  let bestCost = -1;
  let bestCreature = false;
  for (let i = 0; i < foe.hand.length; i += 1) {
    const card = CARDS[foe.hand[i]];
    if (!opponentPlayable(foe.hand[i], foe, cfg)) continue;
    const isCreature = card.type === "creature";
    if (card.cost > bestCost || (card.cost === bestCost && isCreature && !bestCreature)) {
      best = i;
      bestCost = card.cost;
      bestCreature = isCreature;
    }
  }
  return best;
}

function highestAttackIndex(board) {
  let best = -1;
  let bestAtk = -1;
  board.forEach((c, i) => {
    if (c.attack > bestAtk) {
      bestAtk = c.attack;
      best = i;
    }
  });
  return best;
}

function playOpponentCard(run, foe, hero, cfg, handIndex, events) {
  const cardId = foe.hand.splice(handIndex, 1)[0];
  const card = CARDS[cardId];
  foe.mana -= card.cost;
  if (card.type === "creature") {
    run.nextUid += 1;
    foe.board.push(makeInstance(cardId, run.nextUid));
    events.push({ kind: "foe_play_creature", card: cardId });
    return;
  }
  const effect = card.effect;
  if (effect.kind === "bolt") {
    if (hero.life <= effect.amount) {
      hero.life -= effect.amount;
      events.push({ kind: "foe_bolt_face", card: cardId, amount: effect.amount });
    } else {
      const target = highestAttackIndex(hero.board);
      if (target >= 0) {
        damageCreature(hero.board[target], effect.amount);
        cleanupBoard(hero);
        events.push({ kind: "foe_bolt_creature", card: cardId, amount: effect.amount });
      } else {
        hero.life -= effect.amount;
        events.push({ kind: "foe_bolt_face", card: cardId, amount: effect.amount });
      }
    }
  } else if (effect.kind === "buff") {
    // Buff a modest creature rather than stacking one into an unbeatable threat,
    // which keeps the opponent from snowballing a single blowout body.
    let target = -1;
    let bestAtk = -1;
    foe.board.forEach((c, i) => {
      if (c.attack < 6 && c.attack > bestAtk) {
        bestAtk = c.attack;
        target = i;
      }
    });
    if (target >= 0) {
      foe.board[target].attack += effect.attack;
      foe.board[target].health += effect.health;
      foe.board[target].max_health += effect.health;
      events.push({ kind: "foe_buff", card: cardId });
    }
  } else if (effect.kind === "draw") {
    drawCards(foe, effect.count);
    events.push({ kind: "foe_draw", card: cardId, count: effect.count });
  }
}

function opponentAttackPhase(foe, hero, events) {
  const attackerUids = foe.board
    .filter((c) => !c.sick && !c.has_attacked && c.attack > 0)
    .map((c) => c.uid);
  for (const uid of attackerUids) {
    const index = foe.board.findIndex((c) => c.uid === uid);
    if (index < 0) continue;
    const attacker = foe.board[index];
    if (attacker.has_attacked) continue;
    let target = "face";
    if (boardHasTaunt(hero)) {
      // forced onto a taunt: prefer one it kills and survives, else lowest health
      let best = -1;
      let bestHealth = Infinity;
      hero.board.forEach((c, i) => {
        if (c.keyword !== "taunt") return;
        if (opponentKills(attacker, c) && opponentSurvives(attacker, c)) { if (best < 0 || c.attack > hero.board[best].attack) best = i; }
      });
      if (best < 0) hero.board.forEach((c, i) => { if (c.keyword === "taunt" && c.health < bestHealth) { bestHealth = c.health; best = i; } });
      target = best;
    }
    performAttack(foe, index, hero, target, events);
    cleanupBoard(hero);
    cleanupBoard(foe);
    if (hero.life <= 0) break;
  }
}

// Resolve the opponent's entire turn: ramp its mana, draw, play its curve, and
// attack. Mutates the duel in run and returns the list of events. Everything is a
// pure function of the run state, so a planner mirroring the game locally can
// foresee exactly how the opponent responds.
export function opponentTurn(run, cfg) {
  const duel = run.duel;
  const foe = duel.foe;
  const hero = duel.hero;
  const events = [];
  foe.max_mana = Math.min(cfg.mana_cap, foe.max_mana + 1);
  foe.mana = foe.max_mana;
  for (const c of foe.board) {
    c.sick = false;
    c.has_attacked = false;
  }
  drawCards(foe, 1);
  if (foe.life <= 0) return events;
  let guard = 0;
  while (guard < 32) {
    guard += 1;
    const index = chooseOpponentPlay(foe, cfg);
    if (index < 0) break;
    playOpponentCard(run, foe, hero, cfg, index, events);
    if (hero.life <= 0) return events;
  }
  opponentAttackPhase(foe, hero, events);
  return events;
}
