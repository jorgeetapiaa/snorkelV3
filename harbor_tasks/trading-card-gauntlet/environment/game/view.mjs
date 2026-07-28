import { combatModelView } from "./combat.mjs";
import { CARDS } from "./cards.mjs";
import { countCreatures } from "./deck.mjs";

function cardView(id, index) {
  const card = CARDS[id];
  const view = {
    id: card.id,
    name: card.name,
    type: card.type,
    cost: card.cost,
    faction: card.faction,
  };
  if (index !== undefined) view.index = index;
  if (card.type === "creature") {
    view.attack = card.attack;
    view.health = card.health;
    view.keyword = card.keyword;
  } else {
    view.effect = { ...card.effect };
  }
  return view;
}

function creatureView(instance, mine) {
  return {
    uid: instance.uid,
    id: instance.id,
    name: instance.name,
    faction: instance.faction,
    attack: instance.attack,
    health: instance.health,
    max_health: instance.max_health,
    keyword: instance.keyword,
    shield: instance.shield,
    sick: instance.sick,
    has_attacked: instance.has_attacked,
    can_attack: mine ? !instance.sick && !instance.has_attacked && instance.attack > 0 : false,
  };
}

function heroSideView(side) {
  return {
    life: side.life,
    max_life: side.max_life,
    mana: side.mana,
    max_mana: side.max_mana,
    fatigue: side.fatigue,
    deck_count: side.deck.length,
    hand: side.hand.map((id) => cardView(id)),
    board: side.board.map((c) => creatureView(c, true)),
  };
}

function foeSideView(side) {
  return {
    life: side.life,
    max_life: side.max_life,
    mana: side.mana,
    max_mana: side.max_mana,
    fatigue: side.fatigue,
    deck_count: side.deck.length,
    hand_count: side.hand.length,
    board: side.board.map((c) => creatureView(c, false)),
  };
}

// The public view of a run, matching what a player sees. Everything here is
// observable and deterministic given the run seed.
export function publicState(run) {
  const cfg = run.cfg;
  const base = {
    table_id: run.tableId,
    seed: run.seed,
    gauntlet: cfg.name,
    phase: run.phase,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    duels_total: cfg.duels,
    duels_won: run.duels_won,
    duel_index: run.duel ? run.duel.index : run.duelIndex,
    combat_model: combatModelView(),
    last_events: run.last_events,
  };

  if (run.phase === "construct") {
    return {
      ...base,
      deck_rule: { ...cfg.deck_rule },
      pool: run.pool.map((id, index) => cardView(id, index)),
      deck: run.deck.map((id, index) => cardView(id, index)),
      deck_summary: {
        size: run.deck.length,
        creatures: countCreatures(run.deck),
        spells: run.deck.length - countCreatures(run.deck),
      },
    };
  }

  const duel = run.duel;
  return {
    ...base,
    duel: {
      index: duel.index,
      turn: duel.turn,
      turn_cap: cfg.turn_cap,
      whose: duel.whose,
      bounty: cfg.bounty.base + duel.index * cfg.bounty.grow,
      hero: heroSideView(duel.hero),
      foe: foeSideView(duel.foe),
    },
  };
}
