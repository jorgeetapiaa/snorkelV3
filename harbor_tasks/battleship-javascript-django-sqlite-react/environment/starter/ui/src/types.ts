/**
 * Character shown in one cell of the 10x10 target board:
 * "." water, "O" miss, "X" hit (sink also displays as "X").
 */
export type CellSymbol = "." | "O" | "X";

/** Values returned by POST /games/:gameId/shots (field result). */
export type ShotResultApi = "hit" | "miss" | "sink";
