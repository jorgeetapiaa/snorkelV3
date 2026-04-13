import crypto from "node:crypto";
import { BOARD_SIZE, MINE_COUNT, type Cell, type Game } from "./types.js";

const games = new Map<string, Game>();

function inBounds(row: number, col: number): boolean {
  return row >= 0 && row < BOARD_SIZE && col >= 0 && col < BOARD_SIZE;
}

function neighbors(row: number, col: number): Array<[number, number]> {
  const out: Array<[number, number]> = [];
  for (let dr = -1; dr <= 1; dr += 1) {
    for (let dc = -1; dc <= 1; dc += 1) {
      if (dr === 0 && dc === 0) {
        continue;
      }
      const nr = row + dr;
      const nc = col + dc;
      if (inBounds(nr, nc)) {
        out.push([nr, nc]);
      }
    }
  }
  return out;
}

function createEmptyBoard(): Cell[][] {
  return Array.from({ length: BOARD_SIZE }, () =>
    Array.from({ length: BOARD_SIZE }, (): Cell => ({
      mine: false,
      revealed: false,
      flagged: false,
      adjacent: 0
    }))
  );
}

function placeMines(board: Cell[][]): void {
  let placed = 0;
  while (placed < MINE_COUNT) {
    const row = Math.floor(Math.random() * BOARD_SIZE);
    const col = Math.floor(Math.random() * BOARD_SIZE);
    if (board[row][col].mine) {
      continue;
    }
    board[row][col].mine = true;
    placed += 1;
  }
}

function computeAdjacency(board: Cell[][]): void {
  for (let row = 0; row < BOARD_SIZE; row += 1) {
    for (let col = 0; col < BOARD_SIZE; col += 1) {
      if (board[row][col].mine) {
        board[row][col].adjacent = -1;
        continue;
      }
      let count = 0;
      for (const [nr, nc] of neighbors(row, col)) {
        if (board[nr][nc].mine) {
          count += 1;
        }
      }
      board[row][col].adjacent = count;
    }
  }
}

function generateBoard(): Cell[][] {
  const board = createEmptyBoard();
  placeMines(board);
  computeAdjacency(board);
  return board;
}

function revealCascade(game: Game, startRow: number, startCol: number): void {
  const queue: Array<[number, number]> = [[startRow, startCol]];
  const seen = new Set<string>();

  while (queue.length > 0) {
    const [row, col] = queue.shift()!;
    const key = `${row}:${col}`;
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);

    const cell = game.board[row][col];
    if (cell.flagged || cell.revealed) {
      continue;
    }
    cell.revealed = true;

    if (cell.adjacent !== 0 || cell.mine) {
      continue;
    }
    for (const [nr, nc] of neighbors(row, col)) {
      const next = game.board[nr][nc];
      if (!next.revealed && !next.flagged) {
        queue.push([nr, nc]);
      }
    }
  }
}

function checkWin(game: Game): boolean {
  let hiddenSafeCells = 0;
  for (let row = 0; row < BOARD_SIZE; row += 1) {
    for (let col = 0; col < BOARD_SIZE; col += 1) {
      const cell = game.board[row][col];
      if (!cell.mine && !cell.revealed) {
        hiddenSafeCells += 1;
      }
    }
  }
  return hiddenSafeCells === 0;
}

export function createGame(): Game {
  const id = crypto.randomUUID();
  const game: Game = {
    id,
    board: generateBoard(),
    gameOver: false,
    won: false,
    lost: false,
    firstRevealDone: false
  };
  games.set(id, game);
  return game;
}

export function getGame(gameId: string): Game | undefined {
  return games.get(gameId);
}

export function getVisibleBoard(game: Game): number[][] {
  return game.board.map((row) =>
    row.map((cell) => {
      if (cell.flagged) {
        return -2;
      }
      if (!cell.revealed) {
        return -1;
      }
      return Math.max(0, cell.adjacent);
    })
  );
}

export function revealCell(game: Game, row: number, col: number): void {
  if (!inBounds(row, col)) {
    throw new Error("out of bounds");
  }
  if (game.gameOver) {
    throw new Error("game already over");
  }
  const cell = game.board[row][col];
  if (cell.revealed) {
    throw new Error("cell already revealed");
  }
  if (cell.flagged) {
    throw new Error("cannot reveal flagged cell");
  }

  if (!game.firstRevealDone) {
    game.firstRevealDone = true;
    while (game.board[row][col].mine) {
      game.board = generateBoard();
    }
  }

  const target = game.board[row][col];
  if (target.mine) {
    target.revealed = true;
    game.gameOver = true;
    game.lost = true;
    return;
  }

  revealCascade(game, row, col);
  if (checkWin(game)) {
    game.gameOver = true;
    game.won = true;
  }
}

export function toggleFlag(game: Game, row: number, col: number): void {
  if (!inBounds(row, col)) {
    throw new Error("out of bounds");
  }
  if (game.gameOver) {
    throw new Error("game already over");
  }
  const cell = game.board[row][col];
  if (cell.revealed) {
    throw new Error("cannot flag revealed cell");
  }
  cell.flagged = !cell.flagged;
}
