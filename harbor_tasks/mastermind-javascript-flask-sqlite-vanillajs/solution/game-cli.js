#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");
const minimist = require("minimist");
const { apiBaseUrl } = require("./lib/env");
const { requestJson } = require("./lib/api-client");
const { gamesPath, gamePath, guessesPath } = require("./lib/api-paths");

const OUTPUT_DIR = "/app/output";
const SESSION_FILE = path.join(OUTPUT_DIR, "session.json");

function ensureOutputDir() {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}

function writeSession(obj) {
  ensureOutputDir();
  fs.writeFileSync(SESSION_FILE, JSON.stringify(obj, null, 2), "utf8");
}

function readSession() {
  return JSON.parse(fs.readFileSync(SESSION_FILE, "utf8"));
}

function nextCode(current) {
  const g = [...current];
  let i = g.length - 1;
  while (i >= 0) {
    if (g[i] < 5) {
      g[i] += 1;
      return g;
    }
    g[i] = 0;
    i -= 1;
  }
  return null;
}

async function cmdCreateGame(argv) {
  const base = apiBaseUrl();
  const seed = argv.seed !== undefined ? Number(argv.seed) : undefined;
  const body = seed !== undefined && !Number.isNaN(seed) ? { seed } : {};
  const { status, json } = await requestJson(base, "POST", gamesPath(), body);
  if (status !== 201) {
    throw new Error(`create-game failed: ${status} ${JSON.stringify(json)}`);
  }
  const session = { gameId: json.gameId };
  if (seed !== undefined && !Number.isNaN(seed)) session.seed = seed;
  writeSession(session);
  console.log(JSON.stringify(json));
}

async function cmdGuess(argv) {
  const base = apiBaseUrl();
  const gameId = argv.gameId;
  const guess = JSON.parse(argv.guess);
  const { status, json } = await requestJson(base, "POST", guessesPath(gameId), {
    guess,
  });
  if (status !== 200) {
    throw new Error(`guess failed: ${status} ${JSON.stringify(json)}`);
  }
  console.log(JSON.stringify(json));
}

async function cmdStatus(argv) {
  const base = apiBaseUrl();
  const gameId = argv.gameId;
  const { status, json } = await requestJson(base, "GET", gamePath(gameId), null);
  if (status !== 200) {
    throw new Error(`status failed: ${status} ${JSON.stringify(json)}`);
  }
  console.log(JSON.stringify(json));
}

async function cmdRunDemo(argv) {
  const base = apiBaseUrl();
  const seed = argv.seed !== undefined ? Number(argv.seed) : undefined;
  const body = seed !== undefined && !Number.isNaN(seed) ? { seed } : {};
  const cr = await requestJson(base, "POST", gamesPath(), body);
  if (cr.status !== 201) {
    throw new Error(`create failed: ${cr.status}`);
  }
  const gameId = cr.json.gameId;
  let code = [0, 0, 0, 0];
  let last = null;
  while (true) {
    const gr = await requestJson(base, "POST", guessesPath(gameId), { guess: code });
    if (gr.status !== 200) {
      throw new Error(`guess failed: ${gr.status} ${JSON.stringify(gr.json)}`);
    }
    last = gr.json;
    if (last.gameOver) break;
    const n = nextCode(code);
    if (!n) break;
    code = n;
  }
  const st = await requestJson(base, "GET", gamePath(gameId), null);
  if (st.status !== 200) {
    throw new Error(`status failed: ${st.status}`);
  }
  const summary = {
    gameId,
    won: st.json.state === "won",
    guesses: st.json.guesses,
  };
  ensureOutputDir();
  fs.writeFileSync(
    path.join(OUTPUT_DIR, "game_summary.json"),
    JSON.stringify(summary, null, 2),
    "utf8"
  );
  console.log(JSON.stringify({ ok: true, gameId, won: summary.won }));
}

async function main() {
  const argv = minimist(process.argv.slice(2), {
    string: ["gameId", "guess", "name"],
  });
  const cmd = argv._[0];
  try {
    if (cmd === "create-game") {
      await cmdCreateGame(argv);
    } else if (cmd === "guess") {
      await cmdGuess(argv);
    } else if (cmd === "status") {
      await cmdStatus(argv);
    } else if (cmd === "run-demo") {
      await cmdRunDemo(argv);
    } else {
      console.error("Unknown subcommand");
      process.exit(1);
    }
  } catch (e) {
    console.error(String(e));
    process.exit(1);
  }
}

main();
