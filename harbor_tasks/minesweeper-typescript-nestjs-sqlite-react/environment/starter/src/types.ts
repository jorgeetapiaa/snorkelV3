export const BOARD_SIZE = 16;
export const MINE_COUNT = 40;

export type GameState = "active" | "won" | "lost";

export interface Cell {
  mine: boolean;
  revealed: boolean;
  flagged: boolean;
  adjacent: number;
}

export interface Game {
  id: string;
  board: Cell[][];
  gameOver: boolean;
  won: boolean;
  lost: boolean;
  firstRevealDone: boolean;
}

export interface CreateGameRequest {
  seed?: number;
}

export interface CreateGameResponse {
  gameId: string;
}

export interface GameStatusResponse {
  gameId: string;
  state: GameState;
  gameOver: boolean;
  won: boolean;
  lost: boolean;
}

export interface BoardResponse {
  board: number[][];
}

export interface CellActionRequest {
  row: number;
  col: number;
}

export interface RevealResponse {
  board: number[][];
  gameOver: boolean;
  won: boolean;
  lost: boolean;
}

export interface FlagResponse {
  board: number[][];
}

export interface ErrorResponse {
  error: string;
}
