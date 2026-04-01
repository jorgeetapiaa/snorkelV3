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
