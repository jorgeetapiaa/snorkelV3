import fs from "node:fs";

const API_BASE_URL = process.env.API_BASE_URL ?? "http://127.0.0.1:5000";

type RevealResponse = {
  board: number[][];
  gameOver: boolean;
  won: boolean;
  lost: boolean;
};

async function apiFetch(path: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);
  const data = (await response.json()) as unknown;
  if (!response.ok) {
    throw new Error(`API ${path} failed with ${response.status}: ${JSON.stringify(data)}`);
  }
  return data;
}

function pickRandomCell(board: number[][], value: number): [number, number] | null {
  const cells: Array<[number, number]> = [];
  for (let row = 0; row < board.length; row += 1) {
    for (let col = 0; col < board[row].length; col += 1) {
      if (board[row][col] === value) {
        cells.push([row, col]);
      }
    }
  }
  if (cells.length === 0) {
    return null;
  }
  return cells[Math.floor(Math.random() * cells.length)];
}

async function runDemo(): Promise<void> {
  const game = (await apiFetch("/games", {
    method: "POST"
  })) as { gameId: string };
  const gameId = game.gameId;

  let moves = 0;
  let state = (await apiFetch(`/games/${gameId}/reveal`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ row: 8, col: 8 })
  })) as RevealResponse;
  moves += 1;

  while (!state.gameOver) {
    const board = state.board;
    const shouldFlag = Math.random() < 0.2;
    if (shouldFlag) {
      const hiddenForFlag = pickRandomCell(board, -1);
      if (hiddenForFlag) {
        await apiFetch(`/games/${gameId}/flag`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ row: hiddenForFlag[0], col: hiddenForFlag[1] })
        });
        moves += 1;
      }
    }

    const hidden = pickRandomCell(board, -1);
    if (!hidden) {
      break;
    }
    state = (await apiFetch(`/games/${gameId}/reveal`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row: hidden[0], col: hidden[1] })
    })) as RevealResponse;
    moves += 1;
  }

  fs.mkdirSync("/app/output", { recursive: true });
  fs.writeFileSync(
    "/app/output/demo_result.json",
    JSON.stringify(
      {
        gameId,
        outcome: state.won ? "won" : "lost",
        moves
      },
      null,
      2
    )
  );
}

runDemo().catch((error) => {
  process.stderr.write(`${(error as Error).message}\n`);
  process.exit(1);
});
