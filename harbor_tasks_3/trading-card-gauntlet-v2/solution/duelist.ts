// Reactive oracle for the trading-card gauntlet. Construct drafts a curved deck;
// duels run a one-turn beam search over legal plays and attacks, scoring the
// resulting board before the opponent acts. Fully observation-driven.

import type { Move, Observation } from "./engine/gauntlet.ts";
import { CARDS } from "./engine/cards.ts";

type Faction = "ember" | "verdant" | "tidal";
const BEATS: Record<Faction, Faction> = { ember: "verdant", verdant: "tidal", tidal: "ember" };
function beats(a: Faction, b: Faction): boolean {
  return BEATS[a] === b;
}

const KW_VALUE: Record<string, number> = { lifelink: 2, shield: 1.5, taunt: 1.5, haste: 1 };
function creatureValue(c: any): number {
  return (c.attack ?? 0) + (c.health ?? 0) + (KW_VALUE[c.keyword] || 0);
}
function spellValue(c: any): number {
  if (c.effect?.kind === "bolt") return 10 + c.effect.amount;
  if (c.effect?.kind === "draw") return 6;
  return 4;
}

function buildTargetDeck(obs: any): string[] {
  const rule = obs.deck_rule;
  const pool = obs.pool;
  const creatures = pool.filter((c: any) => c.type === "creature");
  const spells = pool.filter((c: any) => c.type === "spell");
  const byCost: Record<number, any[]> = {};
  for (const c of creatures) (byCost[c.cost] = byCost[c.cost] || []).push(c);
  for (const cost of Object.keys(byCost)) {
    byCost[Number(cost)].sort((a: any, b: any) => creatureValue(b) - creatureValue(a));
  }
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

interface Creature {
  uid: number;
  id: string;
  faction: Faction;
  attack: number;
  health: number;
  max_health: number;
  keyword: string | null;
  shield: boolean;
  sick: boolean;
  has_attacked: boolean;
}

interface Sim {
  mana: number;
  heroLife: number;
  foeLife: number;
  hand: any[];
  heroBoard: Creature[];
  foeBoard: Creature[];
  turn: number;
  turnCap: number;
}

function cloneSim(s: Sim): Sim {
  return {
    mana: s.mana,
    heroLife: s.heroLife,
    foeLife: s.foeLife,
    hand: s.hand.map((c) => ({ ...c, effect: c.effect ? { ...c.effect } : undefined })),
    heroBoard: s.heroBoard.map((c) => ({ ...c })),
    foeBoard: s.foeBoard.map((c) => ({ ...c })),
    turn: s.turn,
    turnCap: s.turnCap,
  };
}

function fromObs(obs: any): Sim {
  const d = obs.duel;
  return {
    mana: d.hero.mana,
    heroLife: d.hero.life,
    foeLife: d.foe.life,
    hand: d.hero.hand.map((c: any) => ({ ...c })),
    heroBoard: d.hero.board.map((c: any) => ({ ...c })),
    foeBoard: d.foe.board.map((c: any) => ({ ...c })),
    turn: d.turn,
    turnCap: d.turn_cap,
  };
}

function cleanup(board: Creature[]): void {
  for (let i = board.length - 1; i >= 0; i -= 1) {
    if (board[i].health <= 0) board.splice(i, 1);
  }
}

function hasTaunt(board: Creature[]): boolean {
  return board.some((c) => c.keyword === "taunt");
}

function dmgCreature(c: Creature, amount: number): void {
  if (c.shield) {
    c.shield = false;
    return;
  }
  c.health -= amount;
}

function atkDmg(attacker: Creature, defender: Creature): number {
  return attacker.attack + (beats(attacker.faction, defender.faction) ? 1 : 0);
}

function performAttack(s: Sim, ai: number, target: "face" | number): boolean {
  const attacker = s.heroBoard[ai];
  if (!attacker || attacker.sick || attacker.has_attacked || attacker.attack <= 0) return false;
  if (hasTaunt(s.foeBoard)) {
    if (target === "face") return false;
    if (!s.foeBoard[target] || s.foeBoard[target].keyword !== "taunt") return false;
  }
  if (target === "face") {
    s.foeLife -= attacker.attack;
    if (attacker.keyword === "lifelink") s.heroLife += attacker.attack;
  } else {
    const def = s.foeBoard[target];
    if (!def) return false;
    const ad = atkDmg(attacker, def);
    const dd = def.attack;
    dmgCreature(def, ad);
    dmgCreature(attacker, dd);
    if (attacker.keyword === "lifelink") s.heroLife += ad;
    cleanup(s.foeBoard);
    cleanup(s.heroBoard);
  }
  // attacker may have died
  const still = s.heroBoard.find((c) => c.uid === attacker.uid);
  if (still) still.has_attacked = true;
  return true;
}

function applyPlay(s: Sim, index: number, target?: "face" | number): boolean {
  const card = s.hand[index];
  if (!card || card.cost > s.mana) return false;
  if (card.type === "creature") {
    if (s.heroBoard.length >= 7) return false;
    s.mana -= card.cost;
    s.hand.splice(index, 1);
    const def = CARDS[card.id];
    s.heroBoard.push({
      uid: 10000 + s.heroBoard.length + s.turn * 50 + index,
      id: card.id,
      faction: card.faction,
      attack: def.attack ?? card.attack,
      health: def.health ?? card.health,
      max_health: def.health ?? card.health,
      keyword: def.keyword ?? card.keyword ?? null,
      shield: (def.keyword ?? card.keyword) === "shield",
      sick: (def.keyword ?? card.keyword) !== "haste",
      has_attacked: false,
    });
    return true;
  }
  const effect = card.effect;
  if (!effect) return false;
  if (effect.kind === "bolt") {
    if (target === undefined) return false;
    s.mana -= card.cost;
    s.hand.splice(index, 1);
    if (target === "face") s.foeLife -= effect.amount;
    else {
      if (!s.foeBoard[target]) return false;
      dmgCreature(s.foeBoard[target], effect.amount);
      cleanup(s.foeBoard);
    }
    return true;
  }
  if (effect.kind === "buff") {
    if (typeof target !== "number" || !s.heroBoard[target]) return false;
    s.mana -= card.cost;
    s.hand.splice(index, 1);
    s.heroBoard[target].attack += effect.attack;
    s.heroBoard[target].health += effect.health;
    s.heroBoard[target].max_health += effect.health;
    return true;
  }
  if (effect.kind === "draw") {
    // Approximate: gaining cards we cannot see is worth a flat bonus later.
    s.mana -= card.cost;
    s.hand.splice(index, 1);
    return true;
  }
  return false;
}

function legalMoves(s: Sim): Move[] {
  const moves: Move[] = [];
  for (let i = 0; i < s.hand.length; i += 1) {
    const card = s.hand[i];
    if (card.cost > s.mana) continue;
    if (card.type === "creature") {
      if (s.heroBoard.length < 7) moves.push({ type: "play", index: i });
      continue;
    }
    if (card.effect?.kind === "draw") moves.push({ type: "play", index: i });
    if (card.effect?.kind === "bolt") {
      moves.push({ type: "play", index: i, target: "face" });
      for (let t = 0; t < s.foeBoard.length; t += 1) {
        moves.push({ type: "play", index: i, target: t });
      }
    }
    if (card.effect?.kind === "buff") {
      for (let t = 0; t < s.heroBoard.length; t += 1) {
        moves.push({ type: "play", index: i, target: t });
      }
    }
  }
  for (let i = 0; i < s.heroBoard.length; i += 1) {
    const c = s.heroBoard[i];
    if (c.sick || c.has_attacked || c.attack <= 0) continue;
    if (hasTaunt(s.foeBoard)) {
      s.foeBoard.forEach((f, t) => {
        if (f.keyword === "taunt") moves.push({ type: "attack", index: i, target: t });
      });
    } else {
      moves.push({ type: "attack", index: i, target: "face" });
      for (let t = 0; t < s.foeBoard.length; t += 1) {
        moves.push({ type: "attack", index: i, target: t });
      }
    }
  }
  moves.push({ type: "end" });
  return moves;
}

function boardPower(board: Creature[]): number {
  return board.reduce((s, c) => s + c.attack * 2 + c.health + (KW_VALUE[c.keyword || ""] || 0), 0);
}

function estimateIncoming(s: Sim): number {
  // Approximate the opponent attack phase: smash face unless we have taunt,
  // in which case they chew the lowest-health taunt first then residual face.
  let atk = s.foeBoard.reduce((a, c) => a + c.attack, 0);
  if (!hasTaunt(s.heroBoard)) return atk;
  const taunts = s.heroBoard
    .filter((c) => c.keyword === "taunt")
    .map((c) => c.health + (c.shield ? 3 : 0))
    .sort((a, b) => a - b);
  let block = 0;
  for (const hp of taunts) block += hp;
  return Math.max(0, atk - block);
}

function scoreSim(s: Sim): number {
  if (s.foeLife <= 0) return 1_000_000 + s.heroLife * 10;
  if (s.heroLife <= 0) return -1_000_000;

  const ourClock = s.heroBoard.reduce((a, c) => a + c.attack, 0);
  const theirClock = s.foeBoard.reduce((a, c) => a + c.attack, 0);
  const incoming = estimateIncoming(s);
  const heroAfter = s.heroLife - incoming;
  if (heroAfter <= 0) return -500_000 + heroAfter * 10;

  const turnsUs = Math.ceil(s.foeLife / Math.max(1, ourClock));
  const turnsThem = Math.ceil(heroAfter / Math.max(1, theirClock || 1));
  const turnsLeft = s.turnCap - s.turn + 1;

  let score = heroAfter * 6 - s.foeLife * 4;
  score += boardPower(s.heroBoard) * 3.2;
  score -= boardPower(s.foeBoard) * 4;
  score += Math.min(s.mana, 2) * 0.5;
  score += s.hand.length * 1.5;
  score += Math.max(0, 8 - turnsUs) * 30;
  if (turnsUs <= turnsThem) score += 50;
  if (turnsUs <= 2) score += 120;
  if (turnsUs <= 1) score += 200;
  if (s.turn >= s.turnCap - 4) score += (ourClock - s.foeLife) * 10;
  if (turnsLeft < turnsUs) score -= 350;
  return score;
}

function applyMoveSim(s: Sim, move: Move): Sim | null {
  const next = cloneSim(s);
  if (move.type === "end") return next;
  if (move.type === "play") {
    if (!applyPlay(next, move.index as number, move.target as any)) return null;
    return next;
  }
  if (move.type === "attack") {
    if (!performAttack(next, move.index as number, move.target as any)) return null;
    return next;
  }
  return null;
}

function chooseDuel(obs: any): Move {
  const root = fromObs(obs);
  // Beam search over the rest of this turn; return the first action of the best line.
  type Node = { sim: Sim; first: Move | null; depth: number };
  let beam: Node[] = [{ sim: root, first: null, depth: 0 }];
  let bestFirst: Move = { type: "end" };
  let bestScore = -Infinity;
  const BEAM = 60;
  const MAX_DEPTH = 12;

  for (let depth = 0; depth < MAX_DEPTH; depth += 1) {
    const candidates: { node: Node; score: number; ended: boolean }[] = [];
    for (const node of beam) {
      const moves = legalMoves(node.sim);
      // Cap branching: prefer end, creatures by cost, bolts, attacks to face/trades.
      const ranked = moves
        .map((m) => {
          let prio = 0;
          if (m.type === "end") prio = 1;
          else if (m.type === "play") {
            const c = node.sim.hand[m.index as number];
            prio = 10 + (c?.cost || 0);
            if (c?.effect?.kind === "bolt" && m.target === "face") prio += 5;
          } else if (m.type === "attack") {
            prio = m.target === "face" ? 8 : 7;
          }
          return { m, prio };
        })
        .sort((a, b) => b.prio - a.prio)
        .slice(0, 24)
        .map((x) => x.m);

      for (const move of ranked) {
        const next = applyMoveSim(node.sim, move);
        if (!next) continue;
        const first = node.first ?? move;
        if (move.type === "end" || next.foeLife <= 0) {
          const sc = scoreSim(next) + (next.foeLife <= 0 ? 5000 : 0);
          candidates.push({ node: { sim: next, first, depth: depth + 1 }, score: sc, ended: true });
        } else {
          candidates.push({
            node: { sim: next, first, depth: depth + 1 },
            score: scoreSim(next),
            ended: false,
          });
        }
      }
    }
    if (candidates.length === 0) break;
    candidates.sort((a, b) => b.score - a.score);
    for (const c of candidates) {
      if (c.score > bestScore) {
        bestScore = c.score;
        bestFirst = c.node.first ?? { type: "end" };
      }
    }
    // Continue beam with non-ended lines; keep a few ended for score tracking.
    beam = candidates.filter((c) => !c.ended).slice(0, BEAM).map((c) => c.node);
    if (beam.length === 0) break;
  }

  return bestFirst;
}

export function chooseMove(observation: Observation): Move {
  if (observation.phase === "construct") return chooseConstruct(observation);
  try {
    return chooseDuel(observation);
  } catch {
    return { type: "end" };
  }
}
