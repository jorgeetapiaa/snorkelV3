#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

write_solver() {
  local target="$1"
  cat > "$target" <<'JS'
import { buildRun } from "/app/src/game/index.mjs";
import { simulateDuel } from "/app/src/game/duel.mjs";
import { REACTIONS } from "/app/src/game/data/elements.mjs";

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

const HEAVY = { fire: "flare", frost: "glacier", storm: "thunderhead" };
const LIGHT = { fire: "ember", frost: "frost_shard", storm: "spark" };
const REACTIVE = ["fire", "frost", "storm"];

// The runes worth considering against a challenger: a couple of cheap setup auras
// of the reactive elements it does not resist, several heavy nukes of the element
// it is weak to (never pierced, so the weakness multiplier is kept), and two
// armor-ignoring force options for heavily armored opponents.
function candidateSpells(c) {
  const W = c.weakness;
  const partners = REACTIVE.filter((e) => e !== W);
  const spells = [];
  const add = (base, mods) => spells.push({ base, mods });
  add(LIGHT[W], []);
  add(LIGHT[W], ["kindle"]);
  add(HEAVY[W], ["amplify"]);
  add(HEAVY[W], ["amplify", "kindle"]);
  add(HEAVY[W], ["amplify", "hasten"]);
  add(HEAVY[W], ["kindle"]);
  add(HEAVY[W], ["twin"]);
  for (const p of partners) {
    add(LIGHT[p], []);
    add(LIGHT[p], ["kindle"]);
  }
  add("force_bolt", ["amplify", "pierce"]);
  add("force_bolt", ["pierce"]);
  return spells;
}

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

// Search ordered books of two or three spells, simulate each duel from the mage's
// current health, and keep the winning book that leaves the most health (breaking
// ties toward fewer rounds). Efficient wins conserve health for later bouts and
// for the score.
function chooseBook(hp, c, cfg) {
  const pool = candidateSpells(c);
  let best = null;
  let bestOut = null;
  for (const size of [2, 3]) {
    for (const book of orderedBooks(pool, size)) {
      const out = simulateDuel(hp, c, book, cfg);
      if (!out.win) continue;
      if (
        !bestOut ||
        out.mage_hp > bestOut.mage_hp ||
        (out.mage_hp === bestOut.mage_hp && out.rounds < bestOut.rounds)
      ) {
        best = book;
        bestOut = out;
      }
    }
  }
  if (!best) {
    for (const size of [2, 3]) {
      for (const book of orderedBooks(pool, size)) {
        const out = simulateDuel(hp, c, book, cfg);
        if (!bestOut || out.mage_hp > bestOut.mage_hp) {
          best = book;
          bestOut = out;
        }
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
