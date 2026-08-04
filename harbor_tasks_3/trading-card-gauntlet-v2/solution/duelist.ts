// Reactive oracle for the trading-card gauntlet. It plays purely from each public
// observation (the game is deterministic and fully observable), so no local mirror
// of the engine is required. In the construct phase it drafts a healthy-curve deck
// from the seeded pool and locks it; in each duel it pilots a tempo policy:
// develop the board, use removal on real threats or for lethal, respect taunt,
// trade when behind, and race the enemy hero when ahead.

import type { Move, Observation } from "./engine/gauntlet.ts";

type Faction = "ember" | "verdant" | "tidal";
const BEATS: Record<Faction, Faction> = { ember: "verdant", verdant: "tidal", tidal: "ember" };
function beats(a: Faction, b: Faction): boolean {
  return BEATS[a] === b;
}

const KW_VALUE: Record<string, number> = { lifelink: 2, shield: 1.5, taunt: 1.5, haste: 1 };
function creatureValue(c: any): number {
  return c.attack + c.health + (KW_VALUE[c.keyword] || 0);
}
function spellValue(c: any): number {
  if (c.effect.kind === "bolt") return 10 + c.effect.amount;
  if (c.effect.kind === "draw") return 6;
  return 4;
}

// Build a fixed target deck from the seeded pool with a healthy tempo curve:
// mostly cheap and mid creatures, a couple of top-end threats, and a few
// removal/utility spells, falling back to the nearest available cost.
function buildTargetDeck(obs: any): string[] {
  const rule = obs.deck_rule;
  const pool = obs.pool;
  const creatures = pool.filter((c: any) => c.type === "creature");
  const spells = pool.filter((c: any) => c.type === "spell");
  const byCost: Record<number, any[]> = {};
  for (const c of creatures) (byCost[c.cost] = byCost[c.cost] || []).push(c);
  for (const cost of Object.keys(byCost)) byCost[Number(cost)].sort((a: any, b: any) => creatureValue(b) - creatureValue(a));
  const counts: Record<string, number> = {};
  const target: string[] = [];
  const tryTake = (card: any): boolean => {
    if ((counts[card.id] || 0) >= rule.max_copies) return false;
    counts[card.id] = (counts[card.id] || 0) + 1;
    target.push(card.id);
    return true;
  };
  const pickCreatureAtCost = (cost: number): boolean => {
    for (let off = 0; off < 8; off += 1) {
      for (const list of [byCost[cost - off], byCost[cost + off]]) {
        if (!list) continue;
        for (const card of list) if (tryTake(card)) return true;
      }
    }
    return false;
  };
  for (const cost of [1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 6]) pickCreatureAtCost(cost);
  const spellOrder = [...spells].sort((a: any, b: any) => spellValue(b) - spellValue(a));
  let round = 0;
  while (target.length < rule.deck_size && round < rule.max_copies) {
    for (const c of spellOrder) {
      if (target.length >= rule.deck_size) break;
      if ((counts[c.id] || 0) < rule.max_copies) {
        counts[c.id] = (counts[c.id] || 0) + 1;
        target.push(c.id);
      }
    }
    round += 1;
  }
  const allCreatures = [...creatures].sort((a: any, b: any) => creatureValue(b) - creatureValue(a));
  let guard = 0;
  while (target.length < rule.deck_size && guard++ < 200) {
    let added = false;
    for (const c of allCreatures) {
      if ((counts[c.id] || 0) < rule.max_copies) {
        counts[c.id] = (counts[c.id] || 0) + 1;
        target.push(c.id);
        added = true;
        break;
      }
    }
    if (!added) break;
  }
  return target;
}

function chooseConstruct(obs: any): Move {
  const rule = obs.deck_rule;
  if (obs.deck.length >= rule.deck_size) return { type: "lock" };
  const target = buildTargetDeck(obs);
  const have: Record<string, number> = {};
  for (const c of obs.deck) have[c.id] = (have[c.id] || 0) + 1;
  const need: Record<string, number> = {};
  for (const id of target) need[id] = (need[id] || 0) + 1;
  for (const id of Object.keys(need)) {
    if ((have[id] || 0) < need[id]) {
      return { type: "add", index: obs.pool.find((c: any) => c.id === id).index };
    }
  }
  return { type: "lock" };
}

function canKill(attacker: any, defender: any): boolean {
  if (defender.shield) return false;
  return attacker.attack + (beats(attacker.faction, defender.faction) ? 1 : 0) >= defender.health;
}
function survives(attacker: any, defender: any): boolean {
  if (attacker.shield) return true;
  return attacker.health > defender.attack;
}
function clock(board: any[]): number {
  return board.reduce((s, c) => s + c.attack, 0);
}

// Clock-based tempo/control policy: one move per call, or end when finished.
function chooseDuel(obs: any): Move {
  const d = obs.duel;
  const hero = d.hero;
  const foe = d.foe;
  const taunts = foe.board.filter((c: any) => c.keyword === "taunt");
  const hasTaunt = taunts.length > 0;
  const affordable = (c: any): boolean => c.cost <= hero.mana;
  const findSpell = (kind: string): number =>
    hero.hand.findIndex((c: any) => c.type === "spell" && c.effect.kind === kind && affordable(c));

  const ourClock = clock(hero.board);
  const theirClock = clock(foe.board);
  const turnsUs = Math.ceil(foe.life / Math.max(1, ourClock));
  const turnsThem = Math.ceil(hero.life / Math.max(1, theirClock || 1));
  const race = turnsUs <= turnsThem;

  const drawIdx = findSpell("draw");
  if (drawIdx >= 0 && hero.hand.length <= 6) return { type: "play", index: drawIdx };

  const boltIdx = findSpell("bolt");
  if (boltIdx >= 0) {
    const bolt = hero.hand[boltIdx];
    if (!hasTaunt && foe.life <= bolt.effect.amount) return { type: "play", index: boltIdx, target: "face" };
  }

  const readyClock = hero.board.filter((c: any) => c.can_attack).reduce((s: number, c: any) => s + c.attack, 0);
  if (!hasTaunt && readyClock >= foe.life && readyClock > 0) {
    const idx = hero.board.findIndex((c: any) => c.can_attack);
    if (idx >= 0) return { type: "attack", index: idx, target: "face" };
  }

  if (boltIdx >= 0) {
    const bolt = hero.hand[boltIdx];
    if (hasTaunt) {
      const t = taunts.findIndex((c: any) => !c.shield && c.health <= bolt.effect.amount);
      if (t >= 0) return { type: "play", index: boltIdx, target: foe.board.indexOf(taunts[t]) };
    }
    if (!race) {
      let best = -1;
      let bestAtk = 3;
      foe.board.forEach((c: any, i: number) => {
        if (!c.shield && c.health <= bolt.effect.amount && c.attack > bestAtk) {
          best = i;
          bestAtk = c.attack;
        }
      });
      if (best >= 0) return { type: "play", index: boltIdx, target: best };
    }
  }

  let bestIdx = -1;
  let bestCost = -1;
  hero.hand.forEach((c: any, i: number) => {
    if (c.type === "creature" && affordable(c) && hero.board.length < 7 && c.cost > bestCost) {
      bestIdx = i;
      bestCost = c.cost;
    }
  });
  if (bestIdx >= 0) return { type: "play", index: bestIdx };

  const buffIdx = findSpell("buff");
  if (buffIdx >= 0) {
    const target = hero.board.reduce(
      (bi: number, c: any, i: number, arr: any[]) => (c.can_attack && (bi < 0 || c.attack > arr[bi].attack) ? i : bi),
      -1,
    );
    if (target >= 0 && (race || foe.board.length > 0)) return { type: "play", index: buffIdx, target };
  }

  const attackerIdx = hero.board.findIndex((c: any) => c.can_attack);
  if (attackerIdx >= 0) {
    const attacker = hero.board[attackerIdx];
    if (hasTaunt) {
      let target = foe.board.findIndex((c: any) => c.keyword === "taunt" && canKill(attacker, c) && survives(attacker, c));
      if (target < 0) target = foe.board.findIndex((c: any) => c.keyword === "taunt" && canKill(attacker, c));
      if (target < 0) {
        let bh = Infinity;
        foe.board.forEach((c: any, i: number) => {
          if (c.keyword === "taunt" && c.health < bh) {
            bh = c.health;
            target = i;
          }
        });
      }
      return { type: "attack", index: attackerIdx, target };
    }
    if (race) return { type: "attack", index: attackerIdx, target: "face" };
    let tgt = foe.board.findIndex((c: any) => c.attack >= 3 && canKill(attacker, c) && survives(attacker, c));
    if (tgt < 0) tgt = foe.board.findIndex((c: any) => c.attack >= attacker.attack && canKill(attacker, c));
    if (tgt >= 0) return { type: "attack", index: attackerIdx, target: tgt };
    return { type: "attack", index: attackerIdx, target: "face" };
  }

  return { type: "end" };
}

export function chooseMove(observation: Observation): Move {
  if (observation.phase === "construct") return chooseConstruct(observation);
  try {
    return chooseDuel(observation);
  } catch {
    // Safety net: never stall a duel on an internal error, just pass the turn.
    return { type: "end" };
  }
}
