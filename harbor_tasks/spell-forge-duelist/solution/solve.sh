#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

write_solver() {
  local target="$1"
  cat > "$target" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { simulateDuel } from "/app/src/game/duel.mjs";
import { BASE_RUNE_IDS, MOD_RUNE_IDS } from "/app/src/game/data/runes.mjs";

const baseUrl = process.argv[2];
if (!baseUrl) throw new Error("Usage: node <solver> <base_url>");

async function request(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["content-type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(`${baseUrl}${path}`, options);
  const text = await response.text();
  if (!response.ok) throw new Error(`${method} ${path} ${response.status}: ${text}`);
  return JSON.parse(text);
}

// The full space of individual spells: every base rune with every subset of at
// most two distinct modifier runes. The gauntlet is tight enough that hand-picked
// candidate lists leave health on the table, so the planner searches everything.
function allSpells() {
  const spells = [];
  for (const base of BASE_RUNE_IDS) {
    spells.push({ base, mods: [] });
    for (let i = 0; i < MOD_RUNE_IDS.length; i += 1) {
      spells.push({ base, mods: [MOD_RUNE_IDS[i]] });
      for (let j = i + 1; j < MOD_RUNE_IDS.length; j += 1) {
        spells.push({ base, mods: [MOD_RUNE_IDS[i], MOD_RUNE_IDS[j]] });
      }
    }
  }
  return spells;
}
const POOL = allSpells();

function* orderedBooks(pool, size) {
  if (size === 0) {
    yield [];
    return;
  }
  for (let i = 0; i < pool.length; i += 1) {
    const rest = pool.slice(0, i).concat(pool.slice(i + 1));
    for (const tail of orderedBooks(rest, size - 1)) yield [pool[i], ...tail];
  }
}

// Search ordered spellbooks against the current challenger, simulating each duel
// from the mage's current health with the shipped engine. Books of one or two
// spells are searched exhaustively over the whole pool; for longer books the pool
// is first ranked by solo performance against this challenger and the best twelve
// spells seed the ordered three- and four-spell search. Keeps the winning book
// that leaves the most health, breaking ties toward fewer rounds, so wins stay
// efficient and health is conserved for later bouts and for the score.
function chooseBook(hp, challenger, cfg) {
  let best = null;
  let bestOut = null;
  const consider = (book) => {
    const out = simulateDuel(hp, challenger, book, cfg);
    if (!out.win) return;
    if (
      !bestOut ||
      out.mage_hp > bestOut.mage_hp ||
      (out.mage_hp === bestOut.mage_hp && out.rounds < bestOut.rounds)
    ) {
      best = book;
      bestOut = out;
    }
  };
  for (const size of [1, 2]) {
    for (const book of orderedBooks(POOL, size)) consider(book);
  }
  const scored = POOL.map((sp) => {
    const out = simulateDuel(hp, challenger, [sp], cfg);
    return { sp, key: (out.win ? 1e6 : 0) + out.mage_hp * 100 - out.rounds };
  })
    .sort((a, b) => b.key - a.key)
    .slice(0, 12)
    .map((x) => x.sp);
  for (const size of [3, 4]) {
    for (const book of orderedBooks(scored, size)) consider(book);
  }
  if (!best) {
    for (const book of orderedBooks(scored, 2)) {
      const out = simulateDuel(hp, challenger, book, cfg);
      if (!bestOut || out.mage_hp > bestOut.mage_hp) {
        best = book;
        bestOut = out;
      }
    }
  }
  return best;
}

async function solve() {
  let state = await request("GET", "/state");
  const { cfg, challengers } = buildRun(state.level, state.seed);
  let guard = 0;
  while (state.status !== "complete" && guard < 1000) {
    guard += 1;
    const challenger = challengers[state.bout - 1];
    const book = chooseBook(state.mage.hp, challenger, cfg);
    await request("POST", "/action", { type: "forge", book });
    state = await request("POST", "/action", { type: "duel" });
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
      `defeated=${final.defeated}/${final.bouts_total} mage_hp=${final.mage.hp} ` +
      `status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => {
  console.error(error);
  process.exit(1);
});
JS
  chmod +x "$target" 2>/dev/null || true
}

write_solver "$APP_DIR/solver.mjs"
write_solver "$APP_DIR/solver2.mjs"
