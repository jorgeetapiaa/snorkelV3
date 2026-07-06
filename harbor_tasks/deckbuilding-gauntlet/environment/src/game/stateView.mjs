import { cardData } from "./data/cards.mjs";

function cardView(id) {
  const entry = cardData(id);
  return {
    id,
    name: entry.name,
    type: entry.type,
    cost: entry.cost,
    rarity: entry.rarity,
    effects: entry.effects,
  };
}

function enemyView(enemy) {
  if (!enemy) return null;
  return {
    hp: enemy.hp,
    max_hp: enemy.maxHp,
    block: enemy.block,
    strength: enemy.strength,
    weak: enemy.weak,
    vulnerable: enemy.vulnerable,
    poison: enemy.poison,
    intent: enemy.intent ?? null,
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const fightNumber = run.status === "complete" ? run.fight : run.fight + 1;
  return {
    level: game.level,
    seed: game.seed,
    arena_name: cfg.name,
    fights_total: run.fightsTotal,
    fight: fightNumber,
    phase: run.phase,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    scoring: cfg.scoring,
    hp: run.hp,
    max_hp: run.maxHp,
    wins: run.wins,
    turn: run.turn,
    energy: run.energy,
    block: run.block,
    strength: run.strength,
    dexterity: run.dexterity,
    weak: run.weak,
    vulnerable: run.vulnerable,
    poison: run.poison,
    powers: { ...run.powers },
    hand: run.phase === "combat" ? run.hand.map(cardView) : [],
    draw_count: run.drawPile.length,
    discard_count: run.discardPile.length,
    deck_size: run.deck.length,
    deck: run.deck.slice(),
    enemy: run.phase === "combat" ? enemyView(run.enemy) : null,
    offers: run.phase === "reward" && run.offers ? run.offers.map(cardView) : null,
    server_info: serverInfo(),
  };
}
