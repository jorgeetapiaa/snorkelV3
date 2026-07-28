// Reference pilot for the trading card gauntlet. It plays every table by shelling
// out to the installed game (/app/bin/gauntlet), reading the JSON board the game
// prints after each command, and choosing one move at a time. The game is fully
// deterministic and fully observable, so no local mirror of the engine is needed:
// in the construct phase it drafts a healthy-curve deck from the seeded pool and
// locks it; in each duel it pilots a tempo policy - develop the board, remove real
// threats or go for lethal, respect taunt, trade when behind, race when ahead.

import { spawnSync } from "node:child_process";

const GAUNTLET_BIN = process.env.GAUNTLET_BIN || "/app/bin/gauntlet";

function cli(args) {
  const result = spawnSync("node", [GAUNTLET_BIN, ...args], { encoding: "utf8" });
  return result;
}

function cliJson(args) {
  const result = cli(args);
  if (result.status !== 0) {
    throw new Error(`gauntlet ${args.join(" ")} failed: ${result.stderr || result.stdout}`);
  }
  return JSON.parse(result.stdout);
}

const BEATS = { ember: "verdant", verdant: "tidal", tidal: "ember" };
function beats(a, b) { return BEATS[a] === b; }

const KW_VALUE = { lifelink: 2, shield: 1.5, taunt: 1.5, haste: 1 };
function creatureValue(c) { return c.attack + c.health + (KW_VALUE[c.keyword] || 0); }
function spellValue(c) {
  if (c.effect.kind === "bolt") return 10 + c.effect.amount;
  if (c.effect.kind === "draw") return 6;
  return 4;
}

// Build a fixed target deck from the seeded pool with a healthy tempo curve:
// mostly cheap and mid creatures, a couple of top-end threats, and a few
// removal/utility spells, falling back to the nearest available cost.
function buildTargetDeck(state) {
  const rule = state.deck_rule;
  const pool = state.pool;
  const creatures = pool.filter((c) => c.type === "creature");
  const spells = pool.filter((c) => c.type === "spell");
  const byCost = {};
  for (const c of creatures) (byCost[c.cost] = byCost[c.cost] || []).push(c);
  for (const cost of Object.keys(byCost)) byCost[cost].sort((a, b) => creatureValue(b) - creatureValue(a));
  const counts = {};
  const target = [];
  const tryTake = (card) => {
    if ((counts[card.id] || 0) >= rule.max_copies) return false;
    counts[card.id] = (counts[card.id] || 0) + 1;
    target.push(card.id);
    return true;
  };
  const pickCreatureAtCost = (cost) => {
    for (let off = 0; off < 8; off += 1) {
      for (const list of [byCost[cost - off], byCost[cost + off]]) {
        if (!list) continue;
        for (const card of list) if (tryTake(card)) return true;
      }
    }
    return false;
  };
  for (const cost of [1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 6]) pickCreatureAtCost(cost);
  const spellOrder = [...spells].sort((a, b) => spellValue(b) - spellValue(a));
  let round = 0;
  while (target.length < rule.deck_size && round < rule.max_copies) {
    for (const c of spellOrder) {
      if (target.length >= rule.deck_size) break;
      if ((counts[c.id] || 0) < rule.max_copies) { counts[c.id] = (counts[c.id] || 0) + 1; target.push(c.id); }
    }
    round += 1;
  }
  const allCreatures = [...creatures].sort((a, b) => creatureValue(b) - creatureValue(a));
  let guard = 0;
  while (target.length < rule.deck_size && guard++ < 200) {
    let added = false;
    for (const c of allCreatures) if ((counts[c.id] || 0) < rule.max_copies) { counts[c.id] = (counts[c.id] || 0) + 1; target.push(c.id); added = true; break; }
    if (!added) break;
  }
  return target;
}

function chooseConstruct(state) {
  const rule = state.deck_rule;
  if (state.deck.length >= rule.deck_size) return { type: "lock" };
  const target = buildTargetDeck(state);
  const have = {};
  for (const c of state.deck) have[c.id] = (have[c.id] || 0) + 1;
  const need = {};
  for (const id of target) need[id] = (need[id] || 0) + 1;
  for (const id of Object.keys(need)) {
    if ((have[id] || 0) < need[id]) return { type: "add", index: state.pool.find((c) => c.id === id).index };
  }
  return { type: "lock" };
}

function canKill(attacker, defender) {
  if (defender.shield) return false;
  return attacker.attack + (beats(attacker.faction, defender.faction) ? 1 : 0) >= defender.health;
}
function survives(attacker, defender) {
  if (attacker.shield) return true;
  return attacker.health > defender.attack;
}
function clock(board) { return board.reduce((s, c) => s + c.attack, 0); }

// Clock-based tempo/control policy: one move per call, or end when finished.
function chooseDuel(state) {
  const d = state.duel;
  const hero = d.hero;
  const foe = d.foe;
  const taunts = foe.board.filter((c) => c.keyword === "taunt");
  const hasTaunt = taunts.length > 0;
  const affordable = (c) => c.cost <= hero.mana;
  const findSpell = (kind) => hero.hand.findIndex((c) => c.type === "spell" && c.effect.kind === kind && affordable(c));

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

  const readyClock = hero.board.filter((c) => c.can_attack).reduce((s, c) => s + c.attack, 0);
  if (!hasTaunt && readyClock >= foe.life && readyClock > 0) {
    const idx = hero.board.findIndex((c) => c.can_attack);
    if (idx >= 0) return { type: "attack", index: idx, target: "face" };
  }

  if (boltIdx >= 0) {
    const bolt = hero.hand[boltIdx];
    if (hasTaunt) {
      const t = taunts.findIndex((c) => !c.shield && c.health <= bolt.effect.amount);
      if (t >= 0) return { type: "play", index: boltIdx, target: foe.board.indexOf(taunts[t]) };
    }
    if (!race) {
      let best = -1;
      let bestAtk = 3;
      foe.board.forEach((c, i) => { if (!c.shield && c.health <= bolt.effect.amount && c.attack > bestAtk) { best = i; bestAtk = c.attack; } });
      if (best >= 0) return { type: "play", index: boltIdx, target: best };
    }
  }

  let bestIdx = -1;
  let bestCost = -1;
  hero.hand.forEach((c, i) => { if (c.type === "creature" && affordable(c) && hero.board.length < 7 && c.cost > bestCost) { bestIdx = i; bestCost = c.cost; } });
  if (bestIdx >= 0) return { type: "play", index: bestIdx };

  const buffIdx = findSpell("buff");
  if (buffIdx >= 0) {
    const target = hero.board.reduce((bi, c, i, arr) => (c.can_attack && (bi < 0 || c.attack > arr[bi].attack) ? i : bi), -1);
    if (target >= 0 && (race || foe.board.length > 0)) return { type: "play", index: buffIdx, target };
  }

  const attackerIdx = hero.board.findIndex((c) => c.can_attack);
  if (attackerIdx >= 0) {
    const attacker = hero.board[attackerIdx];
    if (hasTaunt) {
      let target = foe.board.findIndex((c) => c.keyword === "taunt" && canKill(attacker, c) && survives(attacker, c));
      if (target < 0) target = foe.board.findIndex((c) => c.keyword === "taunt" && canKill(attacker, c));
      if (target < 0) {
        let bh = Infinity;
        foe.board.forEach((c, i) => { if (c.keyword === "taunt" && c.health < bh) { bh = c.health; target = i; } });
      }
      return { type: "attack", index: attackerIdx, target };
    }
    if (race) return { type: "attack", index: attackerIdx, target: "face" };
    let tgt = foe.board.findIndex((c) => c.attack >= 3 && canKill(attacker, c) && survives(attacker, c));
    if (tgt < 0) tgt = foe.board.findIndex((c) => c.attack >= attacker.attack && canKill(attacker, c));
    if (tgt >= 0) return { type: "attack", index: attackerIdx, target: tgt };
    return { type: "attack", index: attackerIdx, target: "face" };
  }

  return { type: "end" };
}

function moveToArgs(tableId, action) {
  const args = [action.type, tableId];
  if (action.index !== undefined) args.push(String(action.index));
  if (action.target !== undefined) args.push(action.target === "face" ? "face" : String(action.target));
  return args;
}

function playTable(tableId) {
  cliJson(["reset", tableId]);
  let state = cliJson(["show", tableId]);
  let guard = 0;
  while (state.status !== "complete" && guard < 40000) {
    guard += 1;
    const action = state.phase === "construct" ? chooseConstruct(state) : chooseDuel(state);
    const result = cli(moveToArgs(tableId, action));
    if (result.status !== 0) {
      // Defensive fallback: if a move is somehow rejected mid-duel, end the turn
      // to keep the run progressing rather than stalling.
      if (state.phase === "duel") {
        cli(["end", tableId]);
        state = cliJson(["show", tableId]);
        continue;
      }
      throw new Error(`gauntlet ${moveToArgs(tableId, action).join(" ")} failed: ${result.stderr}`);
    }
    state = JSON.parse(result.stdout);
  }
  return state;
}

const summaries = cliJson(["tables"]);
for (const summary of summaries) {
  const final = playTable(summary.table_id);
  console.log(
    `table=${final.table_id} seed=${final.seed} score=${final.score} ` +
      `duels_won=${final.duels_won}/${final.duels_total} ` +
      `status=${final.status} end_reason=${final.end_reason}`,
  );
}
