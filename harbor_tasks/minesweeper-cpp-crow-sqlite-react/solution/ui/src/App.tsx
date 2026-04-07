import { useMemo, useRef, useState } from "react";

type BoardResponse = { board: number[][] };
type RevealResponse = { board: number[][]; gameOver: boolean; won: boolean; lost: boolean };

function cloneBoard(board: number[][]): number[][] {
  return board.map((row) => [...row]);
}

function applyOptimisticMove(board: number[][], row: number, col: number, flagMode: boolean): number[][] {
  return board.map((boardRow, rowIndex) =>
    boardRow.map((value, colIndex) => {
      if (rowIndex !== row || colIndex !== col) {
        return value;
      }
      if (flagMode) {
        return value === -2 ? -1 : -2;
      }
      return value === -1 ? 0 : value;
    })
  );
}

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

  const gameIdRef = useRef<string>("");
  const [board, setBoard] = useState<number[][]>([]);
  const [flagMode, setFlagMode] = useState<boolean>(false);
  const [status, setStatus] = useState<string>("Click New Game to begin");

  async function createGame(): Promise<void> {
    const response = await fetch(`${apiBase}/games`, { method: "POST" });
    if (!response.ok) {
      setStatus("Failed to create game");
      return;
    }
    const data = (await response.json()) as { gameId: string };
    gameIdRef.current = data.gameId;
    const boardResponse = await fetch(`${apiBase}/games/${data.gameId}/board`);
    const boardData = (await boardResponse.json()) as BoardResponse;
    setBoard(boardData.board);
    setStatus("Game active");
  }

  async function revealOrFlag(row: number, col: number): Promise<void> {
    const activeGameId = gameIdRef.current;
    if (!activeGameId) {
      return;
    }

    const previousBoard = cloneBoard(board);
    const route = flagMode ? "flag" : "reveal";
    setBoard((currentBoard) => applyOptimisticMove(currentBoard, row, col, flagMode));

    const response = await fetch(`${apiBase}/games/${activeGameId}/${route}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row, col })
    });
    const data = (await response.json()) as RevealResponse | BoardResponse | { error: string };
    if (!response.ok) {
      setBoard(previousBoard);
      setStatus("Invalid move");
      return;
    }
    if ("board" in data) {
      setBoard(data.board);
    }
    if ("gameOver" in data && data.gameOver) {
      setStatus(data.won ? "Won" : "Lost");
    }
  }

  function renderCell(value: number): string {
    if (value === -1) {
      return ".";
    }
    if (value === -2) {
      return "F";
    }
    return String(value);
  }

  return (
    <main className="app">
      <h1>Minesweeper</h1>
      <div className="toolbar">
        <button data-testid="new-game" type="button" onClick={createGame}>
          New Game
        </button>
        <button
          data-testid="toggle-flag-mode"
          type="button"
          onClick={() => setFlagMode((value) => !value)}
        >
          {flagMode ? "Flag Mode On" : "Flag Mode Off"}
        </button>
      </div>
      <p>{status}</p>
      <div data-testid="board" className="board">
        {board.map((row, rowIndex) =>
          row.map((value, colIndex) => (
            <button
              data-testid={`cell-${rowIndex}-${colIndex}`}
              key={`${rowIndex}-${colIndex}`}
              type="button"
              className="cell"
              onClick={() => revealOrFlag(rowIndex, colIndex)}
            >
              {renderCell(value)}
            </button>
          ))
        )}
      </div>
    </main>
  );
}

export default App;
