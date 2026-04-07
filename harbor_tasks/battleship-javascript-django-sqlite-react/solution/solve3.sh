#!/usr/bin/env bash
# Milestone 3: React UI (Vite + GridCell).

set -euo pipefail

mkdir -p /app/ui/src/components

cat > /app/ui/src/components/GridCell.tsx << 'GC'
export type GridCellProps = {
  row: number;
  col: number;
  symbol: string;
  onActivate?: () => void;
};

export function GridCell({
  row,
  col,
  symbol,
  onActivate
}: GridCellProps): JSX.Element {
  return (
    <button
      type="button"
      className="grid-cell"
      data-testid={`cell-${row}-${col}`}
      onClick={() => onActivate?.()}
    >
      {symbol}
    </button>
  );
}
GC

cat > /app/ui/src/App.tsx << 'APP'
import { useCallback, useState } from "react";
import { GridCell } from "./components/GridCell";

const BOARD_SIZE = 10;
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000";

const FLEET_P1 = [
  { row: 0, col: 0, length: 5, orientation: "horizontal" },
  { row: 2, col: 0, length: 4, orientation: "horizontal" },
  { row: 4, col: 0, length: 3, orientation: "horizontal" },
  { row: 6, col: 0, length: 3, orientation: "horizontal" },
  { row: 8, col: 0, length: 2, orientation: "horizontal" }
];

const FLEET_P2 = [
  { row: 0, col: 6, length: 5, orientation: "vertical" },
  { row: 1, col: 8, length: 4, orientation: "vertical" },
  { row: 6, col: 6, length: 3, orientation: "vertical" },
  { row: 6, col: 8, length: 3, orientation: "vertical" },
  { row: 8, col: 1, length: 2, orientation: "horizontal" }
];

const P2_SHIP_CELLS: [number, number][] = [
  [0, 6], [1, 6], [2, 6], [3, 6], [4, 6],
  [1, 8], [2, 8], [3, 8], [4, 8],
  [6, 6], [7, 6], [8, 6],
  [6, 8], [7, 8], [8, 8],
  [8, 1], [8, 2]
];

const P2_MISS: [number, number][] = [
  [9, 9], [9, 8], [9, 7], [9, 6], [9, 5], [9, 4], [9, 3], [9, 2], [9, 1],
  [7, 9], [6, 9], [5, 9], [4, 9], [3, 9], [2, 9], [1, 9], [0, 9]
];

async function callApi(
  path: string,
  method: string,
  body?: Record<string, unknown>
): Promise<Record<string, unknown>> {
  const init: RequestInit = { method, headers: {} };
  if (body !== undefined) {
    (init.headers as Record<string, string>)["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  const res = await fetch(`${API_BASE_URL}${path}`, init);
  const text = await res.text();
  const data = text ? (JSON.parse(text) as Record<string, unknown>) : {};
  if (!res.ok) {
    throw new Error(`API ${method} ${path} failed: ${text}`);
  }
  return data;
}

function emptyGrid(): string[][] {
  return Array.from({ length: BOARD_SIZE }, () =>
    Array.from({ length: BOARD_SIZE }, () => ".")
  );
}

function applyShots(grid: string[][], shots: { row: number; col: number; result: string }[]) {
  const next = grid.map((row) => row.slice());
  for (const s of shots) {
    const ch = s.result === "hit" || s.result === "sink" ? "X" : "O";
    if (
      s.row >= 0 &&
      s.row < BOARD_SIZE &&
      s.col >= 0 &&
      s.col < BOARD_SIZE
    ) {
      next[s.row][s.col] = ch;
    }
  }
  return next;
}

function App(): JSX.Element {
  const [grid, setGrid] = useState<string[][]>(() => emptyGrid());
  const [busy, setBusy] = useState(false);
  const [winner, setWinner] = useState<string | null>(null);

  const runDemo = useCallback(async () => {
    setBusy(true);
    setWinner(null);
    setGrid(emptyGrid());
    const p1 = (await callApi("/register", "POST", { name: "UI_1" })) as {
      playerId: string;
    };
    const p2 = (await callApi("/register", "POST", { name: "UI_2" })) as {
      playerId: string;
    };
    const game1 = (await callApi("/games", "POST", { playerId: p1.playerId })) as {
      gameId: string;
    };
    await callApi(`/games/${game1.gameId}/join`, "POST", { playerId: p2.playerId });
    await callApi(`/games/${game1.gameId}/place`, "POST", {
      playerId: p1.playerId,
      ships: FLEET_P1
    });
    await callApi(`/games/${game1.gameId}/place`, "POST", {
      playerId: p2.playerId,
      ships: FLEET_P2
    });

    const p1Shots: { row: number; col: number; result: string }[] = [];
    let gameOver = false;
    let win: string | null = null;

    for (let idx = 0; idx < P2_SHIP_CELLS.length; idx++) {
      const [row, col] = P2_SHIP_CELLS[idx];
      const shot = (await callApi(`/games/${game1.gameId}/shots`, "POST", {
        playerId: p1.playerId,
        row,
        col
      })) as { result: string; gameOver: boolean; winner: string | null };
      p1Shots.push({ row, col, result: shot.result });
      setGrid(applyShots(emptyGrid(), p1Shots));
      gameOver = shot.gameOver;
      win = shot.winner;
      if (gameOver) break;
      const [mr, mc] = P2_MISS[idx % P2_MISS.length];
      const p2Shot = (await callApi(`/games/${game1.gameId}/shots`, "POST", {
        playerId: p2.playerId,
        row: mr,
        col: mc
      })) as { gameOver: boolean; winner: string | null };
      gameOver = p2Shot.gameOver;
      win = p2Shot.winner;
      if (gameOver) break;
    }
    setWinner(win);
    setBusy(false);
  }, []);

  const cells: JSX.Element[] = [];
  for (let r = 0; r < BOARD_SIZE; r++) {
    for (let c = 0; c < BOARD_SIZE; c++) {
      cells.push(
        <GridCell key={`${r}-${c}`} row={r} col={c} symbol={grid[r][c]} />
      );
    }
  }

  return (
    <main className="app">
      <h1>Battleship</h1>
      <button
        type="button"
        data-testid="run-demo"
        disabled={busy}
        onClick={() => void runDemo()}
      >
        Run demo
      </button>
      {winner !== null && winner !== "" && (
        <p data-testid="winner">Winner: {winner}</p>
      )}
      <div data-testid="board" className="board">
        {cells}
      </div>
    </main>
  );
}

export default App;
APP

cd /app/ui && npm install && npm run build
