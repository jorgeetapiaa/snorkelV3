#!/bin/bash
set -euo pipefail

mkdir -p /app/output

cat >/app/output/package.json <<'EOF'
{
  "name": "battleship-api-navigator",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "scripts": {
    "start": "node battleship_main.js"
  },
  "dependencies": {
    "ink": "5.0.1",
    "react": "18.3.1"
  }
}
EOF

cat >/app/output/battleship_api_client.js <<'EOF'
export class BattleshipApiClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl || process.env.BATTLESHIP_API_URL || "http://127.0.0.1:5000";
  }

  async initGame(seed) {
    const response = await fetch(`${this.baseUrl}/game/init`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ seed })
    });
    if (!response.ok) {
      throw new Error(`initGame failed: ${response.status}`);
    }
    return response.json();
  }

  async placeShips(gameId, ships) {
    const response = await fetch(`${this.baseUrl}/game/place-ships`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ gameId, ships })
    });
    if (!response.ok) {
      const text = await response.text();
      throw new Error(`placeShips failed: ${response.status} ${text}`);
    }
    return response.json();
  }

  async attack(gameId, row, col) {
    const response = await fetch(`${this.baseUrl}/game/attack`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ gameId, row, col })
    });
    if (!response.ok) {
      const text = await response.text();
      throw new Error(`attack failed: ${response.status} ${text}`);
    }
    return response.json();
  }

  async getStatus(gameId) {
    const response = await fetch(
      `${this.baseUrl}/game/status?gameId=${encodeURIComponent(gameId)}`
    );
    if (!response.ok) {
      throw new Error(`getStatus failed: ${response.status}`);
    }
    return response.json();
  }
}
EOF

cat >/app/output/battleship_ui.js <<'EOF'
import React from "react";
import { Box, Text, render } from "ink";

export function renderStatus(props) {
  return React.createElement(
    Box,
    { flexDirection: "column" },
    React.createElement(Text, null, `Seed: ${props.seed}`),
    React.createElement(Text, null, `Moves: ${props.moves}`),
    React.createElement(Text, null, `Hits: ${props.hits}`),
    React.createElement(Text, null, `Sunk: ${props.sunkShips}`)
  );
}

export function renderToTerminal(props) {
  return render(renderStatus(props));
}
EOF

cat >/app/output/battleship_main.js <<'EOF'
import fs from "fs";
import { BattleshipApiClient } from "./battleship_api_client.js";
import { renderToTerminal } from "./battleship_ui.js";

const BOARD_SIZE = 10;
const NUM_MATCHES = 40;

const PLAYER_SHIPS = [
  { row: 0, col: 0, length: 5, orientation: "horizontal" },
  { row: 2, col: 0, length: 4, orientation: "horizontal" },
  { row: 0, col: 7, length: 3, orientation: "vertical" },
  { row: 5, col: 0, length: 3, orientation: "vertical" },
  { row: 8, col: 5, length: 2, orientation: "horizontal" }
];

function inBounds(r, c) {
  return r >= 0 && r < BOARD_SIZE && c >= 0 && c < BOARD_SIZE;
}

function cellKey(r, c) {
  return `${r},${c}`;
}

function neighbors(r, c) {
  return [
    [r - 1, c],
    [r + 1, c],
    [r, c - 1],
    [r, c + 1]
  ].filter(([nr, nc]) => inBounds(nr, nc));
}

function chooseShot(status, seen, frontier) {
  while (frontier.length > 0) {
    const [r, c] = frontier.shift();
    if (!seen.has(cellKey(r, c))) {
      return [r, c];
    }
  }

  let best = null;
  let bestScore = -1;
  for (let r = 0; r < BOARD_SIZE; r += 1) {
    for (let c = 0; c < BOARD_SIZE; c += 1) {
      if (seen.has(cellKey(r, c))) {
        continue;
      }
      if ((r + c) % 2 !== 0) {
        continue;
      }
      const centerBias = 10 - Math.abs(4.5 - r) - Math.abs(4.5 - c);
      const score = centerBias;
      if (score > bestScore) {
        bestScore = score;
        best = [r, c];
      }
    }
  }

  if (best) {
    return best;
  }

  for (let r = 0; r < BOARD_SIZE; r += 1) {
    for (let c = 0; c < BOARD_SIZE; c += 1) {
      if (!seen.has(cellKey(r, c))) {
        return [r, c];
      }
    }
  }
  throw new Error("No shots left");
}

async function playOne(client, seed) {
  const init = await client.initGame(seed);
  const gameId = init.gameId;
  await client.placeShips(gameId, PLAYER_SHIPS);

  const shots = [];
  const seen = new Set();
  const frontier = [];
  let status = await client.getStatus(gameId);

  while (status.status !== "won") {
    const [row, col] = chooseShot(status, seen, frontier);
    seen.add(cellKey(row, col));
    shots.push([row, col]);
    const attack = await client.attack(gameId, row, col);

    if (attack.result === "hit" || attack.result === "sunk" || attack.result === "won") {
      for (const [nr, nc] of neighbors(row, col)) {
        const key = cellKey(nr, nc);
        if (!seen.has(key)) {
          frontier.push([nr, nc]);
        }
      }
    }
    status = await client.getStatus(gameId);

    if (shots.length > 100) {
      throw new Error(`Exceeded move budget for seed ${seed}`);
    }
  }

  if (process.env.BATTLESHIP_DISABLE_TUI !== "1") {
    const instance = renderToTerminal({
      seed,
      moves: status.moves,
      hits: status.hits,
      sunkShips: status.sunkShips
    });
    instance.unmount();
  }

  return {
    seed,
    gameId,
    shots,
    moves: shots.length,
    outcome: "won",
    finalKnownBoard: status.knownBoard
  };
}

function writeFinalBoard(knownBoard) {
  const lines = knownBoard.map((row) => row.join(""));
  fs.writeFileSync("/app/final_board.txt", `${lines.join("\n")}\n`, "utf-8");
}

async function main() {
  const client = new BattleshipApiClient();
  const matches = [];

  for (let seed = 0; seed < NUM_MATCHES; seed += 1) {
    const match = await playOne(client, seed);
    matches.push({
      seed: match.seed,
      gameId: match.gameId,
      shots: match.shots,
      moves: match.moves,
      outcome: match.outcome
    });
    if (seed === NUM_MATCHES - 1) {
      writeFinalBoard(match.finalKnownBoard);
    }
  }

  const totalMoves = matches.reduce((acc, m) => acc + m.moves, 0);
  const payload = {
    matches,
    average_moves: totalMoves / matches.length,
    total_matches: matches.length
  };
  fs.writeFileSync("/app/shots.json", `${JSON.stringify(payload, null, 2)}\n`, "utf-8");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
EOF

cd /app/output
npm install --silent
