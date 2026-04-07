import { useMemo, useState } from "react";

import { cellTextFromApiValue } from "./cellDisplay";

type BoardResponse = { board: number[][] };
type RevealResponse = { board: number[][]; gameOver: boolean; won: boolean; lost: boolean };

function App(): JSX.Element {
  const metaEnv = (import.meta as { env?: Record<string, string | undefined> }).env;
  const apiBase = useMemo(
    () =>
      (globalThis as { API_BASE_URL?: string }).API_BASE_URL ??
      metaEnv?.API_BASE_URL ??
      metaEnv?.VITE_API_BASE_URL ??
      "http://127.0.0.1:5000",
    [metaEnv]
  );

  const [gameId, setGameId] = useState<string>("");
  const [board, setBoard] = useState<number[][]>([]);

  async function createGame(): Promise<void> {
    const response = await fetch(`${apiBase}/games`, { method: "POST" });
    if (!response.ok) {
      return;
    }
    const data = (await response.json()) as { gameId: string };
    setGameId(data.gameId);
    const boardResponse = await fetch(`${apiBase}/games/${data.gameId}/board`);
    const boardData = (await boardResponse.json()) as BoardResponse;
    setBoard(boardData.board);
  }

  async function revealCell(row: number, col: number): Promise<void> {
    if (!gameId) {
      return;
    }
    const response = await fetch(`${apiBase}/games/${gameId}/reveal`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row, col })
    });
    const data = (await response.json()) as RevealResponse | { error?: string };
    if (!response.ok) {
      return;
    }
    if ("board" in data) {
      setBoard(data.board);
    }
  }

  return (
    <main className="app">
      <h1>Minesweeper</h1>
      <div className="toolbar">
        <button data-testid="new-game" type="button" onClick={() => void createGame()}>
          New Game
        </button>
      </div>
      <div data-testid="board" className="board">
        {board.map((rowCells, rowIndex) =>
          rowCells.map((value, colIndex) => (
            <button
              data-testid={`cell-${rowIndex}-${colIndex}`}
              key={`${rowIndex}-${colIndex}`}
              type="button"
              className="cell"
              onClick={() => void revealCell(rowIndex, colIndex)}
            >
              {cellTextFromApiValue(value)}
            </button>
          ))
        )}
      </div>
    </main>
  );
}

export default App;
