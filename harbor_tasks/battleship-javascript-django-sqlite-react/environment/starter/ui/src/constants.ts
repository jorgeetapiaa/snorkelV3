import type { CellSymbol } from "./types";

/**
 * Target grid cell characters (matches task instruction and tests).
 * - "." = water (not fired on yet)
 * - "O" = miss
 * - "X" = hit (sink uses the same symbol as hit)
 */
export const BOARD_SIZE = 10;

export const SYMBOL_WATER = ".";
export const SYMBOL_MISS = "O";
export const SYMBOL_HIT = "X";

/** Map API shot result strings to the cell character shown in the grid. */
export function displaySymbolForShotResult(result: string): CellSymbol {
  switch (result.toLowerCase()) {
    case "hit":
      return SYMBOL_HIT;
    case "sink":
      return SYMBOL_HIT;
    case "miss":
      return SYMBOL_MISS;
    default:
      return SYMBOL_WATER;
  }
}
